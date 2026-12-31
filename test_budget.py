import unittest
import turn_budget as b

class BudgetTest(unittest.TestCase):
    def setUp(self):
        self.pair = [dict(role='user',content='Hi'*60),dict(role='assistant',content='Okay'*50)]
        self.msg = [dict(role='system',content='Rules')] + self.pair*20 + [dict(role='user',content='Next?')]

    def test_budget_preserves_policy_and_question(self):
        for window in (512,1024,4096,8192,16384):
            for cap in (16,256,1024,4096):
                p=b.plan(self.msg,window,cap)
                self.assertLessEqual(p.prompt+p.margin+p.cap,window)
                self.assertEqual(p.messages[0],self.msg[0])
                self.assertEqual(p.messages[1:],self.msg[1+2*p.omitted:])
                self.assertGreater(p.cap,0)
        self.assertEqual(len(self.msg),42)

    def test_no_truncated_policy(self):
        with self.assertRaises(ValueError):
            b.plan([dict(role='system',content='あ'*17000),self.msg[-1]],8192,128)

    def test_limits(self):
        self.assertEqual(b.plan(self.pair*99+self.msg[-1:],65536,128).omitted,0)
        for bad in (self.pair*100+self.msg[-1:],self.msg[2:],self.msg[:-1],[]):
            with self.assertRaises(ValueError): b.plan(bad,8192,512)
