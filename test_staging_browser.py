"""Offline browser exercise. Every request is intercepted, including provider URLs."""

import hashlib, hmac, io, json, os, tempfile, time, unittest
from urllib.parse import urlsplit
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
from build_staging import ORIGIN, make_app
from ai_build_engine import generate_build


class Browser(unittest.TestCase):
    def test_customer(self):
        with tempfile.TemporaryDirectory() as folder, sync_playwright() as driver, patch.dict(
            os.environ,
            GOOGLE_CLIENT_ID="fixture",
            STRIPE_TEST_WEBHOOK_SECRET="fixture",
            STRIPE_BUILD_SINGLE_PRICE_ID="price_single",
            STRIPE_BUILD_MONTHLY_PRICE_ID="price_monthly",
        ):
            browser = driver.chromium.launch(executable_path=os.getenv("CHROMIUM"))
            page = browser.new_page()
            page.set_default_timeout(4000)
            data, returns = {}, []
            for name, amount, kind in [
                ("single", 110, "one_time"),
                ("monthly", 500, "recurring"),
            ]:
                price = "price_" + name
                data["prices/" + price] = dict(
                    id=price,
                    active=True,
                    livemode=False,
                    currency="aud",
                    unit_amount=amount,
                    type=kind,
                    recurring=dict(interval="month", interval_count=1),
                )

            def create(**params):
                sid = "cs_test_" + str(len(returns))
                returns.append(
                    params["success_url"].replace("{CHECKOUT_SESSION_ID}", sid)
                )
                price = params["line_items"][0]["price"]
                line = dict(
                    quantity=1,
                    price=dict(id=price),
                    current_period_end=int(time.time()) + 3600,
                )
                amount = data["prices/" + price]["unit_amount"]
                key = "checkout/sessions/" + sid
                data[key] = dict(
                    params,
                    id=sid,
                    livemode=False,
                    status="complete",
                    payment_status="paid",
                    currency="aud",
                    amount_total=amount,
                    payment_intent="pi_demo",
                    subscription="sub_demo",
                )
                data[key + "/line_items"] = dict(data=[line])
                data["subscriptions/sub_demo"] = dict(
                    id="sub_demo",
                    livemode=False,
                    status="active",
                    metadata=params["metadata"],
                    items=dict(data=[line]),
                    latest_invoice="in_demo",
                )
                data["invoices/in_demo"] = dict(
                    livemode=False, status="paid", currency="aud", amount_paid=amount
                )
                return dict(
                    id=sid, livemode=False, url="https://checkout.stripe.com/test"
                )

            def start():
                return make_app(
                    folder + "/db",
                    create=create,
                    get=data.__getitem__,
                    verifier=lambda t, a: dict(
                        aud=a,
                        iss="accounts.google.com",
                        sub="fixture",
                        nonce=t,
                        email_verified=True,
                    ),
                    generator=lambda r, p: generate_build(
                        r,
                        p,
                        transport=lambda b: {
                            "choices": [
                                {
                                    "message": {
                                        "content": json.dumps(
                                            {"selected_ids": ["demo-filter"]}
                                        )
                                    }
                                }
                            ]
                        },
                    ),
                )

            app = start()

            def route_request(route):
                req = route.request
                url = urlsplit(req.url)
                if url.hostname == "accounts.google.com":
                    return route.fulfill(
                        content_type="text/javascript",
                        body="""
                    window.google={accounts:{id:{initialize(c){this.c=c},renderButton(root){
                      const b=document.createElement('button');b.textContent='Test login';
                      b.onclick=()=>this.c.callback({credential:this.c.nonce});root.append(b)
                    }}}}""",
                    )
                if url.hostname == "checkout.stripe.com":
                    return route.fulfill(
                        content_type="text/html",
                        body='<a href="' + returns[-1] + '">Return</a>',
                    )
                assert req.url.startswith(ORIGIN + "/")
                raw = req.post_data_buffer or b""
                headers = req.all_headers()
                out = []
                result = b"".join(
                    app(
                        dict(
                            PATH_INFO=url.path,
                            REQUEST_METHOD=req.method,
                            HTTP_ORIGIN=headers.get("origin", ""),
                            HTTP_COOKIE=headers.get("cookie", ""),
                            CONTENT_LENGTH=str(len(raw)),
                            **{"wsgi.input": io.BytesIO(raw)}
                        ),
                        lambda s, h: out.extend([s, h]),
                    )
                )
                # Playwright's fulfill header map accepts one cookie per name.
                response = dict(reversed(out[1]))
                route.fulfill(status=int(out[0][:3]), headers=response, body=result)

            page.route("**/*", route_request)
            page.goto(ORIGIN)
            page.get_by_text("Test login").click()
            single = page.locator("[data-offer=single]")
            page.fill("#budget", "74")
            single.click()
            expect(page.locator("#status")).to_contain_text("No verified")
            page.fill("#budget", "100")
            page.fill("#plate", "OTHER")
            single.click()
            expect(page.locator("#status")).to_contain_text("No verified")
            self.assertFalse(returns)
            page.fill("#plate", "STBTEST")
            single.click()
            page.get_by_text("Return").click()
            expect(page.locator("#status")).to_contain_text("Report saved")
            app = start()
            page.goto(returns[0])
            expect(page.locator("#status")).to_contain_text("Already saved")
            page.locator("summary").click()
            expect(page.get_by_text("Demo intake filter · A$75.00")).to_be_visible()
            page.locator("[data-offer=monthly]").click()
            page.get_by_text("Return").click()
            expect(page.locator("#status")).to_contain_text("Report saved")
            sub = data["subscriptions/sub_demo"]
            sub["items"]["data"][0]["current_period_end"] += 3600
            sub["cancel_at_period_end"] = True

            def webhook(valid=True):
                raw = json.dumps(
                    dict(
                        livemode=False,
                        type="customer.subscription.updated",
                        data=dict(object=sub),
                    )
                ).encode()
                stamp = str(int(time.time()))
                sig = hmac.new(
                    b"fixture", stamp.encode() + b"." + raw, hashlib.sha256
                ).hexdigest()
                status = []
                app(
                    dict(
                        PATH_INFO="/api/build/webhook",
                        REQUEST_METHOD="POST",
                        CONTENT_LENGTH=str(len(raw)),
                        HTTP_STRIPE_SIGNATURE="t="
                        + stamp
                        + ",v1="
                        + (sig if valid else "wrong"),
                        **{"wsgi.input": io.BytesIO(raw)}
                    ),
                    lambda s, h: status.append(s),
                )
                return status[0]

            self.assertEqual(webhook(False), "400 Bad Request")
            self.assertEqual(webhook(), "200 OK")
            import sqlite3

            with sqlite3.connect(folder + "/db") as db:
                self.assertEqual(
                    db.execute(
                        "SELECT paid_until,status FROM build_subscriptions"
                    ).fetchone(),
                    (
                        sub["items"]["data"][0]["current_period_end"],
                        "cancel_at_period_end",
                    ),
                )
            page.locator("#access button").click()
            expect(page.locator("summary")).to_have_count(3)
            sub["status"] = "canceled"
            self.assertEqual(webhook(), "200 OK")
            page.locator("#access button").click()
            expect(page.locator("#status")).to_contain_text("entitlement required")
            expect(page.locator("summary")).to_have_count(3)
            page.click("#logout")
            expect(page.get_by_text("Test login")).to_be_visible()
            browser.close()
