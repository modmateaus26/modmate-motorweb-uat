import unittest
from unittest.mock import MagicMock
from build_readiness import check


class Readiness(unittest.TestCase):
    def test_check(self):
        for row, expected in [
            (('stb_builds',True,True),'ready'),
            (('stb_builds',True,False),'schema_access_required'),
            (('doadmin',True,True),'unexpected_connection'),
            (('stb_builds',False,True),'unexpected_connection'),
        ]:
            with self.subTest(row=row):
                connect = MagicMock()
                db = connect.return_value.__enter__.return_value
                db.execute.return_value.fetchone.return_value = row
                self.assertEqual(check('fixture',connect),expected)
                self.assertEqual(connect.call_args.kwargs['sslmode'],'verify-full')
                self.assertEqual(db.execute.call_args_list[0].args[0],'SET TRANSACTION READ ONLY')

    def test_production_connections_always_verify_host(self):
        from unittest.mock import patch
        import os
        import build_database
        with patch.dict(os.environ,BUILD_DATABASE_URL='postgresql://fixture'), \
                patch('psycopg.connect') as connect:
            build_database.connect(os.environ['BUILD_DATABASE_URL']).close()
            self.assertEqual(connect.call_args.kwargs['sslmode'],'verify-full')
            self.assertTrue(connect.call_args.kwargs['sslrootcert'].endswith('build-db-ca.pem'))
