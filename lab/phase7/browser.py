"""Local smoke test after npm run build. Requires Playwright, Chromium and uvicorn."""
from pathlib import Path
import os,subprocess,sys,tempfile,time,urllib.request,sqlite3
from playwright.sync_api import sync_playwright


def ready(url):
    for _ in range(100):
        try:
            with urllib.request.urlopen(url,timeout=1):
                return
        except OSError:
            time.sleep(.2)
    raise RuntimeError(url)


def main():
    with tempfile.TemporaryDirectory() as directory:
        env=dict(os.environ,NEXT_TELEMETRY_DISABLED='1',BR7_DEMO=directory)
        boot="""import os,uvicorn
from pathlib import Path
from backend import learning
learning.HOME=Path(os.environ['BR7_DEMO'])
from backend.main import app,get_pipeline
get_pipeline().domain_engine._get_web_api_key=lambda:''
uvicorn.run(app,host='127.0.0.1',port=8000,log_level='warning')"""
        api=subprocess.Popen([sys.executable,'-c',boot],env=env)
        ui=subprocess.Popen(['node','node_modules/next/dist/bin/next','start','-H','127.0.0.1','-p','3177'],env=env)
        try:
            ready('http://127.0.0.1:8000/api/health')
            ready('http://127.0.0.1:3177/')
            assert api.poll() is None and ui.poll() is None
            with sync_playwright() as p:
                b=p.chromium.launch(executable_path=os.getenv('CHROME_BIN'))
                page=b.new_page(reduced_motion="reduce")
                page.set_default_timeout(8000)
                page.goto('http://127.0.0.1:3177/',wait_until='networkidle')
                page.locator('textarea').first.fill("Build a website for the art library. Maybe a blog. The archive should display shelf numbers.")
                page.get_by_role('button',name='Analyse request').click()
                page.get_by_role('tab',name='Verdict').click()
                finding=page.locator('fieldset select').first
                finding.select_option('omitted')
                page.get_by_label('Exact phrase from the client request').fill('shelf numbers')
                page.get_by_label('Why should this change?').fill('The brief explicitly asks for shelf numbers.')
                submit=page.get_by_role('button',name='Submit correction')
                assert submit.is_disabled()
                page.get_by_label('I have permission').check()
                submit.click()
                page.get_by_text('Correction queued',exact=False).wait_for()
                print('PASS: omitted phrase, consent required, server receipt')
                page.set_viewport_size(dict(width=390,height=844))
                finding.select_option(index=2)
                page.get_by_label('Why should this change?').fill('Synthetic disagreement for review only')
                page.get_by_label('I have permission').check()
                submit.click()
                page.get_by_text('Correction queued',exact=False).wait_for()
                print('PASS: selected finding at mobile width')
                b.close()
            with sqlite3.connect(Path(directory)/'reviews.sqlite') as db:
                assert db.execute("select count(*) from reviews where state='pending'").fetchone()[0]==2
            print('PASS: two pending records in disposable database')
        finally:
            for proc in (ui,api):
                proc.terminate()
                proc.wait(timeout=10)


if __name__=='__main__':
    main()
