"""Seed the database with random startup and investor users."""
import random
from app import create_app, db, bcrypt
from app.models import User, Profile

STARTUP_NAMES = [
    "NeuralNest", "FinFlow", "GreenVolt", "MediTrack", "EduSpark",
    "CloudPilot", "AgriSense", "HealthBridge", "DataLoom", "UrbanLoop",
    "SwiftPay", "TalentBase", "EcoChain", "SafeGuard AI", "DeepRoute",
]

INVESTOR_NAMES = [
    "Priya Sharma", "James Okonkwo", "Sofia Reyes", "David Chen",
    "Amara Diallo", "Lucas Hoffmann", "Nina Patel", "Omar Farouq",
    "Elena Vasquez", "Marcus Webb", "Yuki Tanaka", "Fatima Al-Rashid",
]

BIOS_STARTUP = [
    "We use AI to automate financial reconciliation for SMEs, cutting close time by 80%.",
    "A marketplace connecting renewable energy producers directly with enterprise buyers.",
    "Real-time patient monitoring platform that reduces hospital readmission by 35%.",
    "Micro-learning platform tailored to trade workers upskilling on the job.",
    "Developer tooling that auto-generates test suites from production traffic.",
    "Supply chain visibility layer built on top of existing ERP systems.",
    "Climate risk scoring for commercial real estate portfolios.",
    "Embedded insurance API for fintech apps — coverage in under 60 seconds.",
    "AI copilot for legal contract review, trusted by 200+ law firms.",
    "Last-mile logistics OS for emerging markets, optimised for low connectivity.",
]

BIOS_INVESTOR = [
    "Seed-stage investor backing deep tech founders across EMEA and Southeast Asia.",
    "Former operator, now writing first checks into B2B SaaS and climate tech.",
    "Partner at a multi-stage fund. Passionate about healthcare and edtech.",
    "Angel investing in Africa and South Asia. Thesis: underserved markets, outsized returns.",
    "20 years in enterprise software. Now backing the next wave of dev tools.",
    "Focus on pre-seed climate and energy transition companies. Writing $100K–$500K checks.",
    "Consumer and marketplace investor. Love network-effect businesses.",
    "Ex-founder (2 exits). Backing technical founders in fintech and regtech.",
]

LOCATIONS = [
    "San Francisco, CA", "New York, NY", "London, UK", "Berlin, Germany",
    "Singapore", "Nairobi, Kenya", "Toronto, Canada", "Mumbai, India",
    "Amsterdam, Netherlands", "Lagos, Nigeria", "Sydney, Australia", "Dubai, UAE",
]

INDUSTRIES = ["fintech", "healthtech", "edtech", "saas", "ai_ml", "consumer",
              "deeptech", "climate", "ecommerce", "marketplace", "other"]
STAGES = ["idea", "pre_seed", "seed", "series_a", "series_b"]
CHECK_SIZES = ["25k_100k", "100k_500k", "500k_2m", "2m_10m", "10m_plus"]

PASSWORD = "password123"


def create_startup(i):
    email = f"startup{i}@venturelink.dev"
    if User.query.filter_by(email=email).first():
        return None
    hashed = bcrypt.generate_password_hash(PASSWORD).decode("utf-8")
    user = User(email=email, password=hashed, role="startup", email_verified=True)
    db.session.add(user)
    db.session.flush()  # get user.id

    profile = Profile(
        user_id=user.id,
        name=random.choice(STARTUP_NAMES) + (f" {random.randint(2, 9)}" if i > len(STARTUP_NAMES) else ""),
        bio=random.choice(BIOS_STARTUP),
        industry=random.choice(INDUSTRIES),
        location=random.choice(LOCATIONS),
        website=f"https://example-startup{i}.com",
        stage=random.choice(STAGES),
        funding_ask=f"${random.choice([250, 500, 750, 1000, 2000])}K",
        team_size=random.randint(2, 30),
    )
    db.session.add(profile)
    return email


def create_investor(i):
    email = f"investor{i}@venturelink.dev"
    if User.query.filter_by(email=email).first():
        return None
    hashed = bcrypt.generate_password_hash(PASSWORD).decode("utf-8")
    user = User(email=email, password=hashed, role="investor", email_verified=True)
    db.session.add(user)
    db.session.flush()

    profile = Profile(
        user_id=user.id,
        name=random.choice(INVESTOR_NAMES),
        bio=random.choice(BIOS_INVESTOR),
        industry=random.choice(INDUSTRIES),
        location=random.choice(LOCATIONS),
        website=f"https://example-investor{i}.com",
        check_size=random.choice(CHECK_SIZES),
        thesis=random.choice(BIOS_INVESTOR),
        portfolio="Stripe, Airbnb, Figma, Notion",
    )
    db.session.add(profile)
    return email


app = create_app()
with app.app_context():
    created = []
    for i in range(1, 11):
        e = create_startup(i)
        if e:
            created.append(f"startup  {e}")
    for i in range(1, 9):
        e = create_investor(i)
        if e:
            created.append(f"investor {e}")
    db.session.commit()

    print(f"\nCreated {len(created)} users (password: {PASSWORD})\n")
    for line in created:
        print(" ", line)
