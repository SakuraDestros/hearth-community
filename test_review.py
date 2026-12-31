"""Text inspection, provenance and library recovery. Scripted responses only."""
import json,unittest
import hearth,review_tools,test_branch,records
from test_branch import exchange

class History(unittest.TestCase):
    setUp=test_branch.Branches.setUp
    finish=test_branch.Branches.finish
    preview=test_branch.Branches.preview
    send=test_branch.Branches.send
    def test_warning_offline_only(self):
        d=dict(self.base,picks=[1,3],history=self.base['history']+exchange('Update to bin 83.','Bin 83 rather than shelf 47.'))
        review=self.preview(d)
        self.assertIn('reply 3',str(review['warnings']))
        self.assertIn('47',str(review['warnings']))
        self.assertFalse(hasattr(self.backend,'request_body'))
        result=self.finish(d,self.send(d,review))
        self.assertEqual(result['kept'],[1,3])
        self.assertEqual(self.backend.request_body['messages'],review['messages'])
        self.assertNotIn('warnings',self.backend.request_body)
        self.assertNotIn('excluded exchange',str(result))
        self.assertEqual(len(result['items']),2)
    def test_exact_matches_only_from_kept_text(self):
        history=exchange('Purple otter.','Old box 47. Never saved token')+exchange('New box 83.','Purple Otter in ４７')
        findings=review_tools.warnings(history,[2])
        self.assertIn('purple otter',str(findings))
        self.assertIn('47',str(findings))
        self.assertNotIn('saved',str(findings))
        self.assertFalse(review_tools.warnings(history,[]))
    def test_saved_continuation(self):
        c=self.finish(self.base,self.send(self.base))
        data=dict(self.base,history=c['history']+exchange('Then?','Next.'),anchorId=c['id'],kind='chat')
        i=self.call('save',data)[0]['id']
        stored=self.app.store.load(i,self.alice)['data']
        self.assertEqual(stored['parent'],c['parent'])
        self.assertEqual(stored['kept'],[1])
        with self.assertRaises(ValueError):
            self.call('save',dict(data,space=self.bob))
        with self.assertRaises(ValueError):
            self.call('save',dict(data,history=exchange('Substitute','Answer')))
        records.copy_library(self.app.store.path,self.home/'good')
        self.call('delete',dict(id=c['parent'],space=self.alice))
        records.copy_library(self.app.store.path,self.home/'independent')
    def test_reject_bad_branch(self):
        c=self.finish(self.base,self.send(self.base))
        data=self.app.store.load(c['id'],self.alice)['data']
        dst=self.home/'invalid'
        for overrides in [dict(kept=[2]),dict(kept=[100]),dict(parent=c['id']),dict(kept=[True])]:
            with self.app.store.connection(True) as db:
                db.execute('UPDATE items SET body=? WHERE id=?',(json.dumps(dict(data,**overrides)),c['id']))
            with self.assertRaises(ValueError):records.copy_library(self.app.store.path,dst)
            self.assertFalse(dst.exists())
    def test_copy_of_different_companion(self):
        c=self.finish(self.base,self.send(self.base))
        with self.app.store.connection(True) as db:
            db.execute('UPDATE items SET space=? WHERE id=?',(self.bob,c['parent']))
        with self.assertRaises(ValueError):records.copy_library(self.app.store.path,self.home/'bad')


class PackageAndTiming(unittest.TestCase):
    def test_visible_draft_clock(self):
        import completion
        seen=[]
        timer=completion.FirstText(seen.append,iter([10.0,12.25]).__next__)
        self.assertIsNone(timer.seconds)
        timer('  ')
        self.assertIsNone(timer.seconds)
        timer('Visible')
        timer('Visible answer')
        self.assertEqual(timer.seconds,2.25)
        self.assertEqual(seen[-1],'Visible answer')
    def test_file_check(self):
        import check_package,hashlib,tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            manifest=base/'SHA256SUMS.txt'
            content=''
            for name in ['check_package.py','hearth.py']:
                (base/name).write_bytes(b'fixture')
                content+=hashlib.sha256(b'fixture').hexdigest()+'  '+name+'\n'
            manifest.write_text(content)
            self.assertEqual(check_package.verify(base),2)
            (base/'hearth.py').write_bytes(b'unexpected')
            with self.assertRaises(ValueError):check_package.verify(base)
            manifest.write_text(content.replace('check_package.py','../outside'))
            with self.assertRaises(ValueError):check_package.verify(base)

