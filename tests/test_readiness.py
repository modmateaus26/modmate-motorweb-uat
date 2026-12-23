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
