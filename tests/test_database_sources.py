import unittest
from unittest.mock import Mock
from ops.restrict_database import apply, APP, CLUSTER, RULE


def response(data):
    r = Mock(status_code=200)
    r.json.return_value = data
    return r


class Sources(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.cluster = response({'database':dict(id=CLUSTER,name='shopthebuild-production-syd',
            region='syd1',engine='pg',status='online')})

    def test_set_and_verify(self):
        self.client.get.side_effect = [self.cluster,response({'rules':[]}),response({'rules':[RULE]})]
        self.client.put.return_value.status_code = 204
        self.assertEqual(apply(self.client),'Verified app-only rule')
        self.assertEqual(self.client.put.call_args.kwargs['json'],{'rules':[dict(type='app',value=APP)]})

    def test_unchanged(self):
        self.client.get.side_effect = [self.cluster,response({'rules':[RULE]})]
        apply(self.client)
        self.client.put.assert_not_called()

    def test_preserves_other_sources(self):
        self.client.get.side_effect = [self.cluster,response({'rules':[dict(type='app',value='different')]})]
        with self.assertRaises(RuntimeError):
            apply(self.client)
        self.client.put.assert_not_called()
