import csv
import io
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, Form, HTTPException, Query, Request, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import desc, or_
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from app.config import settings
from app.database import Base, engine, get_db
from app.email_service import send_password_reset_email
from app.ml_service import ml_service
from app.models import EmailLog, PasswordResetRequest, Prediction, User
from app.schemas import (
    AdminResetDecision,
    ChangePasswordRequest,
    PredictionCreate,
    PredictionUpdate,
    ProfileUpdate,
)
from app.security import (
    generate_temp_password,
    get_session_user,
    hash_password,
    require_api_admin,
    require_api_user,
    verify_password,
)

ROOT_DIR = Path(__file__).resolve().parent.parent

app = FastAPI(title="Diorite — Startup Profit Intelligence", version="1.0.0")
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.SECRET_KEY,
    session_cookie="diorite_session",
    same_site="lax",
    https_only=False,
)

app.mount("/static", StaticFiles(directory=str(ROOT_DIR / "static")), name="static")
templates = Jinja2Templates(directory=str(ROOT_DIR / "templates"))


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)


def serialize_prediction(p: Prediction) -> dict:
    return {
        "id": p.id,
        "startup_name": p.startup_name,
        "rd_spend": round(p.rd_spend, 2),
        "administration": round(p.administration, 2),
        "marketing_spend": round(p.marketing_spend, 2),
        "state": p.state,
        "predicted_profit": round(p.predicted_profit, 2),
        "created_at": p.created_at.strftime("%Y-%m-%d %H:%M"),
        "updated_at": p.updated_at.strftime("%Y-%m-%d %H:%M") if p.updated_at else "",
    }


def serialize_reset_request(r: PasswordResetRequest) -> dict:
    return {
        "id": r.id,
        "user_id": r.user_id,
        "user_name": r.user.full_name if r.user else "Unknown",
        "email": r.email,
        "reason": r.reason,
        "status": r.status,
        "generated_temp_password": r.generated_temp_password or "",
        "admin_note": r.admin_note or "",
        "email_sent": r.email_sent,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M"),
        "reviewed_at": r.reviewed_at.strftime("%Y-%m-%d %H:%M") if r.reviewed_at else "-",
    }


# =====================================================================
# PUBLIC PAGES
# =====================================================================

@app.get("/", response_class=HTMLResponse)
def landing_page(request: Request, db: Session = Depends(get_db)):
    user = get_session_user(request, db)
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "user": user,
            "meta": ml_service.metadata,
            "active_page": "home",
        },
    )


@app.get("/contact", response_class=HTMLResponse)
def contact_page(request: Request, db: Session = Depends(get_db)):
    user = get_session_user(request, db)
    return templates.TemplateResponse(
        request=request,
        name="contact.html",
        context={
            "user": user,
            "active_page": "contact",
        },
    )


# =====================================================================
# AUTHENTICATION PAGES & ACTIONS
# =====================================================================

@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request, db: Session = Depends(get_db)):
    if get_session_user(request, db):
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"user": None, "error": None, "info": request.query_params.get("msg"), "active_page": "login"},
    )


@app.post("/login", response_class=HTMLResponse)
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    normalized = email.strip().lower()
    user = db.query(User).filter(User.email.ilike(normalized)).first()
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={
                "user": None,
                "error": "Invalid email address or password.",
                "info": None,
                "active_page": "login",
            },
            status_code=400,
        )

    request.session["user_id"] = user.id
    request.session["role"] = user.role
    dest = "/admin" if user.role == "admin" else "/dashboard"
    return RedirectResponse(url=dest, status_code=302)


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request, db: Session = Depends(get_db)):
    if get_session_user(request, db):
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={"user": None, "error": None, "active_page": "register"},
    )


@app.post("/register", response_class=HTMLResponse)
def register_submit(
    request: Request,
    full_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...),
    db: Session = Depends(get_db),
):
    full_name_clean = full_name.strip()
    email_clean = email.strip().lower()

    if len(full_name_clean) < 2:
        error = "Full name must be at least 2 characters."
    elif len(password) < 6:
        error = "Password must be at least 6 characters."
    elif password != confirm_password:
        error = "Password confirmation does not match."
    elif db.query(User).filter(User.email.ilike(email_clean)).first():
        error = "An account with this email already exists."
    else:
        error = None

    if error:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"user": None, "error": error, "active_page": "register"},
            status_code=400,
        )

    new_user = User(
        full_name=full_name_clean,
        email=email_clean,
        password_hash=hash_password(password),
        role="user",
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    request.session["user_id"] = new_user.id
    request.session["role"] = new_user.role
    return RedirectResponse(url="/dashboard", status_code=302)


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/?logged_out=1", status_code=302)


@app.get("/forgot-password", response_class=HTMLResponse)
def forgot_password_page(request: Request, db: Session = Depends(get_db)):
    user = get_session_user(request, db)
    return templates.TemplateResponse(
        request=request,
        name="forgot_password.html",
        context={"user": user, "error": None, "success": None, "active_page": "login"},
    )


@app.post("/forgot-password", response_class=HTMLResponse)
def forgot_password_submit(
    request: Request,
    email: str = Form(...),
    reason: str = Form("Forgot account password"),
    db: Session = Depends(get_db),
):
    email_clean = email.strip().lower()
    target_user = db.query(User).filter(User.email.ilike(email_clean)).first()
    if not target_user:
        return templates.TemplateResponse(
            request=request,
            name="forgot_password.html",
            context={
                "user": None,
                "error": "No Diorite account found with that email address.",
                "success": None,
                "active_page": "login",
            },
            status_code=404,
        )

    existing_pending = (
        db.query(PasswordResetRequest)
        .filter(
            PasswordResetRequest.user_id == target_user.id,
            PasswordResetRequest.status == "pending",
        )
        .first()
    )
    if existing_pending:
        return templates.TemplateResponse(
            request=request,
            name="forgot_password.html",
            context={
                "user": None,
                "error": None,
                "success": "A password reset request for this email is already pending administrator approval. Once approved, your temporary password will be emailed to you.",
                "active_page": "login",
            },
        )

    req = PasswordResetRequest(
        user_id=target_user.id,
        email=target_user.email,
        reason=reason.strip() or "Forgot account password",
        status="pending",
    )
    db.add(req)
    db.commit()

    return templates.TemplateResponse(
        request=request,
        name="forgot_password.html",
        context={
            "user": None,
            "error": None,
            "success": f"Reset request #{req.id} submitted! An administrator must review and approve your request before your temporary password is sent via email to {target_user.email}.",
            "active_page": "login",
        },
    )


# =====================================================================
# PRIVATE PAGES (DASHBOARD, PROFILE, ADMIN)
# =====================================================================

@app.get("/dashboard", response_class=HTMLResponse)
def dashboard_page(request: Request, db: Session = Depends(get_db)):
    user = get_session_user(request, db)
    if not user:
        return RedirectResponse(url="/login?msg=Please+sign+in+to+access+the+dashboard", status_code=302)
    return templates.TemplateResponse(
        request=request,
        name="dashboard.html",
        context={
            "user": user,
            "meta": ml_service.metadata,
            "active_page": "dashboard",
        },
    )


@app.get("/profile", response_class=HTMLResponse)
def profile_page(request: Request, db: Session = Depends(get_db)):
    user = get_session_user(request, db)
    if not user:
        return RedirectResponse(url="/login?msg=Please+sign+in+to+manage+your+profile", status_code=302)
    return templates.TemplateResponse(
        request=request,
        name="profile.html",
        context={"user": user, "active_page": "profile"},
    )


@app.get("/admin", response_class=HTMLResponse)
def admin_page(request: Request, db: Session = Depends(get_db)):
    user = get_session_user(request, db)
    if not user:
        return RedirectResponse(url="/login?msg=Admin+sign+in+required", status_code=302)
    if user.role != "admin":
        return RedirectResponse(url="/dashboard", status_code=302)

    requests_list = (
        db.query(PasswordResetRequest)
        .order_by(desc(PasswordResetRequest.created_at))
        .all()
    )
    email_logs = db.query(EmailLog).order_by(desc(EmailLog.created_at)).limit(25).all()
    total_users = db.query(User).count()
    total_predictions = db.query(Prediction).count()
    pending_count = sum(1 for r in requests_list if r.status == "pending")

    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "user": user,
            "reset_requests": [serialize_reset_request(r) for r in requests_list],
            "email_logs": email_logs,
            "stats": {
                "total_users": total_users,
                "total_predictions": total_predictions,
                "pending_resets": pending_count,
                "emails_sent": len(email_logs),
            },
            "active_page": "admin",
        },
    )


# =====================================================================
# JSON API — PREDICTIONS CRUD + KPI + CSV EXPORT
# =====================================================================

@app.get("/api/model-info")
def api_model_info():
    return ml_service.metadata


@app.get("/api/predictions")
def api_list_predictions(
    request: Request,
    search: Optional[str] = Query(default=None),
    state: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    user = require_api_user(request, db)
    query = db.query(Prediction).filter(Prediction.user_id == user.id)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Prediction.startup_name.ilike(term),
                Prediction.state.ilike(term),
            )
        )
    if state and state in ("New York", "California", "Florida"):
        query = query.filter(Prediction.state == state)

    items = query.order_by(desc(Prediction.created_at), desc(Prediction.id)).all()

    # Compute KPIs over all user records (so KPIs stay accurate)
    all_user_items = db.query(Prediction).filter(Prediction.user_id == user.id).all()
    total_count = len(all_user_items)
    if total_count > 0:
        profits = [p.predicted_profit for p in all_user_items]
        avg_profit = round(sum(profits) / total_count, 2)
        max_profit = round(max(profits), 2)
        total_rd = round(sum(p.rd_spend for p in all_user_items), 2)
    else:
        avg_profit = 0.0
        max_profit = 0.0
        total_rd = 0.0

    return {
        "predictions": [serialize_prediction(p) for p in items],
        "kpi": {
            "total_predictions": total_count,
            "avg_profit": avg_profit,
            "max_profit": max_profit,
            "total_rd_spend": total_rd,
        },
    }


@app.post("/api/predictions", status_code=201)
def api_create_prediction(
    payload: PredictionCreate,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_api_user(request, db)
    predicted_profit = ml_service.predict_profit(
        rd_spend=payload.rd_spend,
        administration=payload.administration,
        marketing_spend=payload.marketing_spend,
        state=payload.state,
    )

    record = Prediction(
        user_id=user.id,
        startup_name=payload.startup_name,
        rd_spend=payload.rd_spend,
        administration=payload.administration,
        marketing_spend=payload.marketing_spend,
        state=payload.state,
        predicted_profit=predicted_profit,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"message": "Prediction calculated and saved.", "prediction": serialize_prediction(record)}


@app.put("/api/predictions/{prediction_id}")
def api_update_prediction(
    prediction_id: int,
    payload: PredictionUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_api_user(request, db)
    record = (
        db.query(Prediction)
        .filter(Prediction.id == prediction_id, Prediction.user_id == user.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Prediction record not found.")

    predicted_profit = ml_service.predict_profit(
        rd_spend=payload.rd_spend,
        administration=payload.administration,
        marketing_spend=payload.marketing_spend,
        state=payload.state,
    )

    record.startup_name = payload.startup_name
    record.rd_spend = payload.rd_spend
    record.administration = payload.administration
    record.marketing_spend = payload.marketing_spend
    record.state = payload.state
    record.predicted_profit = predicted_profit
    record.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

    db.commit()
    db.refresh(record)
    return {"message": "Prediction updated and recalculated.", "prediction": serialize_prediction(record)}


@app.delete("/api/predictions/{prediction_id}")
def api_delete_prediction(
    prediction_id: int,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_api_user(request, db)
    record = (
        db.query(Prediction)
        .filter(Prediction.id == prediction_id, Prediction.user_id == user.id)
        .first()
    )
    if not record:
        raise HTTPException(status_code=404, detail="Prediction record not found.")

    db.delete(record)
    db.commit()
    return {"message": "Prediction deleted successfully.", "id": prediction_id}


@app.get("/api/predictions/export/csv")
def api_export_csv(request: Request, db: Session = Depends(get_db)):
    user = require_api_user(request, db)
    items = (
        db.query(Prediction)
        .filter(Prediction.user_id == user.id)
        .order_by(desc(Prediction.created_at))
        .all()
    )

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "ID",
        "Startup Name",
        "R&D Spend (USD)",
        "Administration (USD)",
        "Marketing Spend (USD)",
        "State",
        "Predicted Profit (USD)",
        "Created At",
    ])
    for p in items:
        writer.writerow([
            p.id,
            p.startup_name,
            f"{p.rd_spend:.2f}",
            f"{p.administration:.2f}",
            f"{p.marketing_spend:.2f}",
            p.state,
            f"{p.predicted_profit:.2f}",
            p.created_at.strftime("%Y-%m-%d %H:%M"),
        ])

    output.seek(0)
    filename = f"diorite_predictions_{user.id}.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


# =====================================================================
# JSON API — PROFILE & PASSWORD MANAGEMENT
# =====================================================================

@app.put("/api/profile")
def api_update_profile(
    payload: ProfileUpdate,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_api_user(request, db)
    user.full_name = payload.full_name.strip()
    user.company_name = (payload.company_name or "").strip()
    user.bio = (payload.bio or "").strip()
    user.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    db.refresh(user)
    return {
        "message": "Profile updated successfully.",
        "user": {
            "full_name": user.full_name,
            "email": user.email,
            "company_name": user.company_name,
            "bio": user.bio,
        },
    }


@app.put("/api/profile/password")
def api_change_password(
    payload: ChangePasswordRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    user = require_api_user(request, db)
    if not verify_password(payload.current_password, user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    if payload.new_password != payload.confirm_password:
        raise HTTPException(status_code=400, detail="New passwords do not match.")

    user.password_hash = hash_password(payload.new_password)
    user.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return {"message": "Password changed successfully."}


# =====================================================================
# JSON API — ADMIN PASSWORD RESET APPROVAL + EMAIL DISPATCH
# =====================================================================

@app.post("/api/admin/reset-requests/{req_id}/approve")
def api_admin_approve_reset(
    req_id: int,
    payload: AdminResetDecision,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = require_api_admin(request, db)
    reset_req = db.query(PasswordResetRequest).filter(PasswordResetRequest.id == req_id).first()
    if not reset_req:
        raise HTTPException(status_code=404, detail="Password reset request not found.")
    if reset_req.status != "pending":
        raise HTTPException(status_code=400, detail="This request has already been processed.")

    target_user = db.query(User).filter(User.id == reset_req.user_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="Associated user account no longer exists.")

    temp_pw = generate_temp_password()
    target_user.password_hash = hash_password(temp_pw)
    target_user.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

    reset_req.status = "approved"
    reset_req.generated_temp_password = temp_pw
    reset_req.reviewed_by = admin.id
    reset_req.admin_note = (payload.admin_note or "Approved by administrator").strip()
    reset_req.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    reset_req.email_sent = True

    db.commit()

    email_log = send_password_reset_email(
        db=db,
        recipient_email=target_user.email,
        full_name=target_user.full_name,
        temp_password=temp_pw,
        admin_note=reset_req.admin_note,
    )

    return {
        "message": f"Approved! Temporary password dispatched to {target_user.email} ({email_log.delivery_mode}).",
        "temp_password": temp_pw,
        "delivery_mode": email_log.delivery_mode,
        "request": serialize_reset_request(reset_req),
    }


@app.post("/api/admin/reset-requests/{req_id}/reject")
def api_admin_reject_reset(
    req_id: int,
    payload: AdminResetDecision,
    request: Request,
    db: Session = Depends(get_db),
):
    admin = require_api_admin(request, db)
    reset_req = db.query(PasswordResetRequest).filter(PasswordResetRequest.id == req_id).first()
    if not reset_req:
        raise HTTPException(status_code=404, detail="Password reset request not found.")
    if reset_req.status != "pending":
        raise HTTPException(status_code=400, detail="This request has already been processed.")

    reset_req.status = "rejected"
    reset_req.reviewed_by = admin.id
    reset_req.admin_note = (payload.admin_note or "Rejected by administrator").strip()
    reset_req.reviewed_at = datetime.now(timezone.utc).replace(tzinfo=None)
    reset_req.email_sent = False
    db.commit()

    return {
        "message": f"Password reset request #{req_id} rejected.",
        "request": serialize_reset_request(reset_req),
    }
