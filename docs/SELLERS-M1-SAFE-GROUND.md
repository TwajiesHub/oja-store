# Seller milestone 1: safe ground

Before real sellers and real money arrive, test work and live work must not be able to
touch each other. This milestone is the code half of that, plus the steps only the owner
can do in Supabase, Vercel, Paystack and Mailgun.

## What the code now does

| Guard | How it works | Where |
| --- | --- | --- |
| Live key only on production | A `sk_live_` key is ignored unless Vercel says the deployment is `production` (`VERCEL_ENV`). On a preview or a laptop a live key turns payments off instead of charging anyone. | `api/config.py` |
| Demo brands can be hidden | `HIDE_DEMO_BRANDS=true` takes the six made-up brands off the brand list, brand pages, products, edits, the bag and checkout. The brands, products and past orders stay in the database, and turning it off brings them back. Shoppers' saved bags drop hidden items the next time they load, as they do for any product that stops being sold. Edits keep only pieces from brands on sale and disappear when none are left. | `api/visibility.py` |
| A setup check anyone can read | `GET /api/health` now also reports `environment` (`production`, `preview`, `local`), `payments` (`test`, `live`, `off`) and `demo_brands` (`shown`, `hidden`). It never shows a key or an address. | `api/index.py` |

## Steps for the owner

Do these in order. Nothing here needs a code change.

1. **A separate database for previews.** Today previews and the live site share one
   Supabase project, so a preview test order sits beside real ones.
   - Supabase's Free plan allows two active free projects per organization, counted
     across its owners and admins, and paused projects don't count. If the TwajiesHub
     organization already has two active projects, either pause one you aren't using or
     wait until Ọjà moves to a paid plan before going live.
   - Create the new project (for example `oja-preview`), in the same region as Ọjà.
   - Turn on Google sign-in there the same way as on the Ọjà project, and add the preview
     addresses to its allowed redirect URLs.
   - Locally, put the new project's session pooler string in `DATABASE_URL_SESSION` and run
     `python -m scripts.init_db --supabase` to create the tables and the demo catalogue.
   - In Vercel, Settings, Environment Variables, set these for **Preview** only, from the
     new project: `DATABASE_URL` (transaction pooler, port 6543), `VITE_SUPABASE_URL`,
     `VITE_SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_JWKS_URL`. Leave Production as it is.
2. **Split the Paystack keys.** In Vercel, `PAYSTACK_SECRET_KEY` should be the test key for
   Preview and Development. Production keeps the test key until milestone 8 (go-live);
   only then does Production get the live key. The live key never goes anywhere else.
3. **Mailgun domain.** The sandbox only emails addresses added by hand. Add a domain you
   own in Mailgun (a subdomain such as `mail.yourdomain.ng` is usual), add the DNS records
   Mailgun lists at your domain registrar, wait for Mailgun to show it verified, then set
   `MAILGUN_DOMAIN` and `MAILGUN_FROM` in Vercel for Production. Previews can stay on the sandbox.
4. **Hide the demo brands** when real brands are ready, by setting `HIDE_DEMO_BRANDS=true`
   in Vercel for Production (and Preview, to test it first). Not before: the shop would be
   empty until sellers exist.
   The home page copy still talks about six brands, so it needs new words at the same time;
   the cover story's caption and its Owambe link already hide themselves when that edit is gone.

## How to check it worked

Open `/api/health` on a preview and on production:

- Preview: `"environment": "preview"`, `"payments": "test"`, and a brand count from the
  preview database.
- Production today: `"environment": "production"`, `"payments": "test"`, `"demo_brands": "shown"`.
