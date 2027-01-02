import base64
from contextlib import closing
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

from account_sessions import Sessions
from build_database import connect
from marketplace import API, Marketplace


class MarketplaceTests(unittest.TestCase):
    origin = 'https://api.shopthebuild.com.au'

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = str(Path(directory.name) / 'builds.db')
        self.sessions = Sessions(self.db)
        with closing(connect(self.db)) as db, db:
            db.execute("""CREATE TABLE commercial_orders (
                        id TEXT PRIMARY KEY, owner TEXT NOT NULL, state TEXT NOT NULL,
                        plate TEXT NOT NULL, vehicle TEXT NOT NULL, offer TEXT NOT NULL,
                        created INTEGER NOT NULL, sid TEXT UNIQUE, payment TEXT UNIQUE,
                        phase TEXT NOT NULL)""")
            for account, offer, phase, payment in (
                ('unlimited', 'unlimited', 'paid', 'pi_paid_unlimited'),
                ('single', 'single', 'paid', 'pi_paid_single'),
                ('pending', 'unlimited', 'pending', None),
                ('no-payment', 'unlimited', 'paid', None),
            ):
                db.execute("INSERT INTO commercial_orders VALUES (?,?,?,?,?,?,?,NULL,?,?)",
                           (account, account, 'VIC', 'FIXTURE', 'fixture', offer, 1, payment, phase))
        with patch.dict(os.environ, {'MARKETPLACE_MODERATOR_ACCOUNTS': 'moderator'}):
            self.app = Marketplace(self.db, self.sessions, self.origin)
        photo = BytesIO()
        Image.new('RGB', (10, 10), 'black').save(photo, 'PNG')
        self.listing = dict(
            action='list', title='Rear wheels', price='150.50', condition='Used',
            fitment='VF Commodore', suburb='Melton', state='VIC',
            description='Set of two.', contact_type='email', contact='seller@example.invalid',
            share_contact=True, photos=[base64.b64encode(photo.getvalue()).decode()],
        )

    def request(self, *, owner=None, data=None, path=API, query='', origin=None):
        cookie = self.sessions.cookie(self.sessions.issue(owner)).split(';')[0] if owner else ''
        body = json.dumps(data).encode() if data is not None else b''
        status = []
        result = b''.join(self.app({
            'PATH_INFO': path, 'HTTP_COOKIE': cookie, 'QUERY_STRING': query,
            'REQUEST_METHOD': 'POST' if data is not None else 'GET',
            'HTTP_ORIGIN': self.origin if origin is None else origin,
            'CONTENT_TYPE': 'application/json', 'CONTENT_LENGTH': str(len(body)),
            'wsgi.input': BytesIO(body),
        }, lambda response, headers: status.append(int(response[:3]))))
        return status[0], json.loads(result) if path == API else result

    def test_only_the_owner_of_a_paid_unlimited_order_can_submit(self):
        self.assertEqual(self.request(data=self.listing)[0], 401)
        for owner in ('single', 'pending', 'no-payment', 'other'):
            with self.subTest(owner=owner):
                self.assertFalse(self.request(owner=owner)[1]['can_sell'])
                self.assertEqual(self.request(owner=owner, data=self.listing)[0], 403)
        self.assertTrue(self.request(owner='unlimited')[1]['can_sell'])
        self.assertEqual(self.request(owner='unlimited', data=self.listing)[0], 201)

    def test_pending_is_private_and_public_buyer_can_contact_after_approval(self):
        _, posted = self.request(owner='unlimited', data=self.listing)
        listing_id = posted['id']
        contact_query = 'contact=' + listing_id
        image_path = API + '/photo/' + listing_id + '/0'
        self.assertEqual(self.request()[1]['listings'], [])
        self.assertEqual(self.request(query=contact_query)[0], 404)
        self.assertEqual(self.request(path=image_path)[0], 404)
        self.assertEqual(self.request(owner='unlimited', path=image_path)[0], 200)
        action = {'action': 'approve', 'id': listing_id}
        self.assertEqual(self.request(owner='unlimited', data=action)[0], 403)
        self.assertEqual(self.request(owner='moderator', data=action)[0], 200)
        found = self.request(query='q=commodore&state=VIC')[1]['listings']
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]['price_cents'], 15050)
        self.assertNotIn('contact', found[0])
        self.assertNotIn('owner', found[0])
        self.assertEqual(self.request(query=contact_query)[1]['contact'], self.listing['contact'])
        self.assertEqual(self.request(path=image_path)[1][:2], b'\xff\xd8')
        self.assertEqual(self.request(query='q=commodore&state=NSW')[1]['listings'], [])
        self.assertEqual(self.request(query='q=%25')[1]['listings'], [])

    def test_owner_can_mark_sold_but_another_account_cannot(self):
        _, posted = self.request(owner='unlimited', data=self.listing)
        listing_id = posted['id']
        self.request(owner='moderator', data={'action': 'approve', 'id': listing_id})
        action = {'action': 'sold', 'id': listing_id}
        self.assertEqual(self.request(owner='other', data=action)[0], 404)
        self.assertEqual(self.request(owner='unlimited', data=action)[0], 200)
        self.assertEqual(self.request()[1]['listings'], [])
        self.assertEqual(self.request(query='contact=' + listing_id)[0], 404)
        self.assertEqual(self.request(owner='unlimited', data={'action': 'remove', 'id': listing_id})[0], 200)
        self.assertEqual(self.request(owner='unlimited', path=API + '/photo/' + listing_id + '/0')[0], 404)

    def test_write_requires_same_origin_consent_and_valid_photos(self):
        self.assertEqual(self.request(owner='unlimited', data=self.listing, origin='https://example.invalid')[0], 403)
        no_consent = dict(self.listing, share_contact=False)
        self.assertEqual(self.request(owner='unlimited', data=no_consent)[0], 400)
        invalid_image = dict(self.listing, photos=[base64.b64encode(b'<svg></svg>').decode()])
        self.assertEqual(self.request(owner='unlimited', data=invalid_image)[0], 400)
