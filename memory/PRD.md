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

## Iteration 2 (Apr 27, 2026) — Niche cleanup + product expansion + Add-to-Bag UX
- Skincare niche: dermatologist section explicitly disabled (DB + migrations default).
- Cosmetics niche: routine creator CTA section disabled (`cta_section.enabled=false` in DB + migrations default).
- Added 10 new sample products (5 skincare + 5 cosmetics) → 22 total samples across the two niches:
  - Skincare adds: Retinol Night Renewal Cream, AHA+BHA Exfoliating Toner, Rose Clay Detox Mask, Ceramide Body Lotion, Rosewater Face Mist
  - Cosmetics adds: Smudge-Proof Kajal, Glow Highlighter Stick, Matte Finish Foundation, Creamy Coverage Concealer, Plumping Lip Gloss
- Added `setProductQty`/`getProductQty` cart helpers in `/app/frontend/src/pages/Homepage.js`.
- New reusable `AddToBagButton` component (`/app/frontend/src/components/AddToBagButton.js`):
  - Shows "Add to Bag" CTA when product not in cart
  - Switches to a `[− qty +]` stepper (with cart-event listener) once added
  - Two variants: pill (cards) and block (Shop grid)
  - Wired into `ConcernCategoryPage.ProductCard` and `ShopPage.js`
- Verified admin → public sync end-to-end via API:
  - PUT `/api/admin/products/{slug}` with `X-Admin-Token` header updates badge → reflected on `/api/products/{slug}` instantly.
- Admin panel surface area confirmed: Products, Banners (Hero Carousel manager), Combos, Coupons, Site Settings, Niche Customization (per-niche Hero/Carousel/Bestsellers/CTA/Reviews/FAQ/Dermatologist/Visibility/CircularStrip), Concerns & Categories.

## Iteration 3 (Apr 27, 2026) — URL analyzer + offer price + multi-badges + back buttons + admin-only coupons

### Backend
- **`/app/backend/services/product_scraper.py`** (new): scrape product + reviews from any URL.
  - Strategy: JSON-LD → site-specific selectors (Amazon, Flipkart, Nykaa) → AI fallback (Claude Sonnet 4.5 via emergentintegrations).
  - Endpoints (admin-only): `POST /api/admin/scrape/product`, `POST /api/admin/scrape/reviews`, `POST /api/admin/scrape/reviews-bulk`.
- **Product model** (`routes/products.py`) extended:
  - `badges: List[str]` (multi-select; legacy `badge` retained for back-compat)
  - `offer_price`, `offer_label`, `offer_ends_at` (3rd-tier flash deal)
  - `source_url`, `imported_reviews`
- **Reviews API**: `GET /products/{slug}/reviews`, `PUT /admin/products/{slug}/reviews`.
- **Coupons**: new `show_on_cart` + `description` fields. `GET /api/coupons/public` returns only admin-created, active, non-expired, non-exhausted coupons that have `show_on_cart=true`.
- Backfilled `show_on_cart=True` on the 4 existing coupons.
- Added `EMERGENT_LLM_KEY` to `/app/backend/.env`; installed `beautifulsoup4` + `lxml`.

### Frontend
- **AdminProducts**: 
  - "⚡ Analyze URL → Auto-fill" button + `URLAnalyzerModal` component → pastes URL, gets structured product JSON, one-click to populate name/slug/short_name/MRP/prepaid/COD/images.
  - **`BadgeChips`** multi-select chip group with 8 presets (Bestseller, New Launch, Daily Essential, Limited Edition, Trending, Premium, Combo Deal, Eco-Friendly) + custom badge add. Saved to both `badges[]` and legacy `badge` for compatibility.
  - **Offer Price** + **Offer Label** inputs in both new-product and edit-product panels.
- **CartPage**: replaced hardcoded coupons (WELCOME50/FEB25/GLOW10) with API call to `/api/coupons/public` — only admin-created/visible coupons render on the cart.
- **`/app/frontend/src/components/BackButton.js`** (new): reusable back-pill component.
- **Back button injected** into 16 customer-facing pages: Categories, ConcernCategoryPage, ShopPage, ConsultationPage, AccountPage, TrackOrder, OrderSuccessPage, SearchResults, BlogList, RoutinePage, AboutPage, ContactPage, PrivacyPage, TermsPage, RefundPolicyPage, ShippingPolicyPage.
- **ProductDetailPage**: prefers `imported_reviews` (from admin Reviews import) when ≥3 entries exist.

### Verification
- Scraper end-to-end: posted our own product URL → returned `{success:True, name, price=699, mrp, images, rating}`.
- Public coupons endpoint returns 4 admin coupons with auto-generated descriptions like "₹25 OFF on orders above ₹499".
- Cart screenshot confirms 4 admin coupons rendered (APR26, APRGLOW, MAYEARLY, WELCOME50). Categories screenshot confirms back button.

### Pending
- Employee password-reset UI polish (admin endpoints already exist, role permissions already exist) — needs UI confirmation pass.
- Strict template enforcement on ProductDetailPage — current template already covers Hero / Price / Add-to-Cart / Sticky CTA / Trust strip / Ingredients / Benefits / How-to-Use / Reviews / FAQ / Related, with auto-fallbacks for empty fields.
