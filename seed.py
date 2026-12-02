import psycopg

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.ml_service import ml_service
from app.models import Prediction, User
from app.security import hash_password


def ensure_database_exists():
    if not settings.DATABASE_URL.startswith("postgresql"):
        return
    try:
        with psycopg.connect(
            dbname="postgres",
            user=settings.DB_USER,
            password=settings.DB_PASSWORD,
            host=settings.DB_HOST,
            port=settings.DB_PORT,
            autocommit=True,
        ) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (settings.DB_NAME,))
                if not cur.fetchone():
                    cur.execute(f'CREATE DATABASE "{settings.DB_NAME}"')
                    print(f"[+] Created PostgreSQL database: {settings.DB_NAME}")
                else:
                    print(f"[=] PostgreSQL database already exists: {settings.DB_NAME}")
    except Exception as exc:
        print(f"[!] Could not auto-create database ({exc}).")


def seed_data():
    ensure_database_exists()
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        demo_user = db.query(User).filter(User.email == "user1@diorite.app").first()
        if not demo_user:
            demo_user = User(
                full_name="Alex Rivera",
                email="user1@diorite.app",
                password_hash=hash_password("user123123"),
                role="user",
                company_name="Northstar Venture Studio",
                bio="Startup financial analyst modeling R&D and go-to-market capital efficiency.",
            )
            db.add(demo_user)
            db.commit()
            db.refresh(demo_user)
            print("[+] Seeded Demo User: user1@diorite.app / user123123")
        else:
            demo_user.password_hash = hash_password("user123123")
            db.commit()
            print("[=] Demo User verified: user1@diorite.app")

        demo_admin = db.query(User).filter(User.email == "HeroZes@diorite.app").first()
        if not demo_admin:
            demo_admin = User(
                full_name="Razzes (Admin)",
                email="HeroZes@diorite.app",
                password_hash=hash_password("a+b1x1+b2x2+bnxn"),
                role="admin",
                company_name="Diorite Intelligence HQ",
                bio="Platform owner and security administrator.",
            )
            db.add(demo_admin)
            db.commit()
            db.refresh(demo_admin)
            print("[+] Seeded Demo Admin: HeroZes@diorite.app / a+b1x1+b2x2+bnxn")
        else:
            demo_admin.password_hash = hash_password("a+b1x1+b2x2+bnxn")
            db.commit()
            print("[=] Demo Admin verified: HeroZes@diorite.app")

        if db.query(Prediction).filter(Prediction.user_id == demo_user.id).count() == 0:
            user_scenarios = [
                ("Apex Cloud Robotics - Q1", 162500.00, 148000.00, 440000.00, "New York"),
                ("Vanguard BioHealth - Series A", 142100.00, 91400.00, 366000.00, "Florida"),
                ("Solstice FinTech Core", 119900.00, 156500.00, 256500.00, "California"),
                ("Kestrel Autonomous Logistics", 101900.00, 110600.00, 229000.00, "New York"),
                ("Harbor Grid Energy SaaS", 78000.00, 121500.00, 264000.00, "California"),
                ("Meridian MedTech Diagnostics", 66000.00, 182600.00, 118000.00, "Florida"),
                ("Cobalt Edge Security - Seed", 46000.00, 99800.00, 210000.00, "New York"),
                ("Boreal Retail Analytics", 28700.00, 118500.00, 172000.00, "California"),
            ]
            for name, rd, adm, mkt, st in user_scenarios:
                db.add(
                    Prediction(
                        user_id=demo_user.id,
                        startup_name=name,
                        rd_spend=rd,
                        administration=adm,
                        marketing_spend=mkt,
                        state=st,
                        predicted_profit=ml_service.predict_profit(rd, adm, mkt, st),
                    )
                )
            db.commit()
            print(f"[+] Seeded {len(user_scenarios)} startup simulations for user1@diorite.app")

        if db.query(Prediction).filter(Prediction.user_id == demo_admin.id).count() == 0:
            admin_scenarios = [
                ("Diorite Benchmark Alpha", 153440.00, 101145.00, 407934.00, "New York"),
                ("Diorite Benchmark Beta", 94657.00, 145077.00, 282574.00, "California"),
            ]
            for name, rd, adm, mkt, st in admin_scenarios:
                db.add(
                    Prediction(
                        user_id=demo_admin.id,
                        startup_name=name,
                        rd_spend=rd,
                        administration=adm,
                        marketing_spend=mkt,
                        state=st,
                        predicted_profit=ml_service.predict_profit(rd, adm, mkt, st),
                    )
                )
            db.commit()
            print(f"[+] Seeded {len(admin_scenarios)} benchmark simulations for HeroZes@diorite.app")

        print("\n[OK] Diorite database seeding complete!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_data()