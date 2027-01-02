import unittest
from dyno_preview import preview, is_preview_path

class DynoPreviewTests(unittest.TestCase):
    def call(self,path,method='GET'):
        received=[]
        data=preview({'PATH_INFO':path,'REQUEST_METHOD':method},lambda status,headers:received.append((status,dict(headers))))
        return *received[0], b''.join(data)
    def test_index_and_script_are_real_staging_files(self):
        status,headers,data=self.call('/dyno-preview/')
        self.assertEqual(status,'200 OK')
        self.assertIn(b'STAGING DYNO PREVIEW',data)
        self.assertIn(b'id="dynoPanel"',data)
        self.assertIn('noindex',headers['X-Robots-Tag'])
        self.assertIn("form-action 'none'",headers['Content-Security-Policy'])
        self.assertEqual(self.call('/dyno-preview/dyno.js')[0],'200 OK')
        self.assertEqual(self.call('/dyno-preview/dyno.css')[0],'200 OK')
    def test_payment_lookup_and_analytics_overrides(self):
        self.assertIn(b'PAYWALL_ENABLED = false',self.call('/dyno-preview/paywall-config.js')[2])
        self.assertIn(b'/dyno-preview/disabled',self.call('/dyno-preview/motorweb-config.js')[2])
        self.assertIn(b"STB_GA4_ID = ''",self.call('/dyno-preview/analytics-config.js')[2])
    def test_read_only_route_rejects_private_and_traversal(self):
        for p in ('/dyno-preview/../build_staging.py','/dyno-preview/%2e%2e/app.py','/dyno-preview/admin/index.html','/dyno-preview/pilot.html','/dyno-preview/api/build/checkout','/dyno-preview/disabled','/dyno-preview/.git/config'):
            self.assertEqual(self.call(p)[0],'404 Not Found',p)
        self.assertEqual(self.call('/dyno-preview/','POST')[0],'405 Method Not Allowed')
        self.assertEqual(self.call('/dyno-preview/','HEAD')[2],b'')
        self.assertFalse(is_preview_path('/api/build/checkout'))
        self.assertFalse(is_preview_path('/'))
    def test_redirect(self):
        self.assertEqual(self.call('/dyno-preview')[1]['Location'],'/dyno-preview/')
if __name__=='__main__': unittest.main()
