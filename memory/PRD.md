# Celesta Glow (Cg7) - Skincare E-commerce

## Original Problem Statement
"https://github.com/shadnazar/Cg7/tree/main, analyse it and start building it"
User chose option 1a: Clone the GitHub repo into `/app` and continue building / extending it.

## Overview
Celesta Glow is a multi-niche skincare/cosmetics e-commerce platform (FastAPI + React + MongoDB) targeting Indian customers. It includes admin panel, employee portal, AI-driven skin analysis, blog system, consultation booking, multi-banner hero carousel, and a TBL (To-Be-Launched) product/preorder system.

## Architecture
- Backend: FastAPI (`/app/backend/server.py` + `routes/` + `services/` + `models/`)
- Frontend: React 19 + CRA + craco + Tailwind + shadcn/ui (`/app/frontend/src`)
- DB: MongoDB (idempotent migrations on startup)
- Auth: Custom admin token (`celestaglow2024`) via `X-Admin-Token` header / session token

## What's Already Implemented (from cloned repo, as of Apr 27, 2026)
- Phase 1 complete:
  - Responsive layout (desktop/tablet/mobile)
  - Multi-banner hero carousel with admin manager + autoplay
  - TBL (To-Be-Launched) products with 25-day countdown + Preorder
  - Admin login tablet-friendly fixes
  - 5 sample products (anti-aging-serum live; 4 others TBL)
  - Auto-flip TBL → launched on date passing
- Pages: Home, Shop, Product Detail, Cart, Checkout, Order Success, Track Order, Account, Skin Analysis (Consultation), Blog, Categories, Concerns, Routine, About, Contact, Policy pages, Search
- Admin panel: Products, Banners, Orders, Customers, Coupons, Site Settings, Blog, Analytics, Retention, User Journey, WhatsApp, SEO
- Employee portal: Dashboard, Orders, Customers, Blogs, Consultations, LandingPages, Analytics
- Services: AI content/skin analyzer, blog generator, Delhivery shipping, WhatsApp, referrals, image, customer service
- 17 products + 3 combos + concerns/categories seeded

## Setup Done in This Session
- Cloned `shadnazar/Cg7` into `/app`
- Preserved `/app/backend/.env` (MONGO_URL, DB_NAME, CORS_ORIGINS)
- Preserved `/app/frontend/.env` (REACT_APP_BACKEND_URL)
- `pip install -r requirements.txt` ✅
- `yarn install` ✅
- `supervisorctl restart backend frontend` ✅ — both RUNNING
- Verified: homepage renders, GET /api/products returns 17 products with TBL fields

## Admin Credentials
- Admin token: `celestaglow2024` (header: `X-Admin-Token`)

## Next Action Items (Backlog)
- P0: User to specify next phase (checkout/payments, user auth, reviews, AI skin analysis enhancements, etc.)
- P1: Address ESLint warnings on missing useEffect deps in admin/employee pages
- P1: Verify all integrations have necessary credentials (Delhivery, WhatsApp, Razorpay/Stripe, AI keys)

## Future / Backlog
- Payment gateway hardening (Stripe/Razorpay live keys)
- Email/SMS notifications for orders
- PWA / push notifications
- Performance optimization (lazy-load admin/employee bundles)
