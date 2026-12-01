import os,tempfile,unittest
os.environ['DB_PATH']=tempfile.mkdtemp()+'/test.db'
from app import command,confirm,state,Command,Action,preview
from fastapi import HTTPException
class TestFlow(unittest.TestCase):
    def test_sale(self):
        before=state(); r=command(Command(text='Ramesh ko 2 kilo chawal aur 1 litre tel diya, 350 rupaye udhaar likh do')); self.assertEqual(r['preview']['total'],35000); confirm(r['token']); confirm(r['token']); after=state(); self.assertEqual(after['products'][0]['stock'],before['products'][0]['stock']-2); self.assertEqual(after['customers'][0]['balance'],35000); self.assertEqual(len(after['sales']),1)
    def test_stock_rejection(self):
        with self.assertRaises(HTTPException): preview(Action(kind='sale',items=[{'product':1,'qty':9999}]))
if __name__=='__main__': unittest.main()
