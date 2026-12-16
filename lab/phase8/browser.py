"""Disposable localhost integration test. Build the frontend first."""
import csv, os, secrets, sys, subprocess, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from lab.phase7.browser import ready


def exercise(page):
    button=lambda s:page.get_by_role('button',name=s,exact=True)
    choose=lambda k,v:page.get_by_label(k,exact=True).select_option(v)
    page.get_by_text('93.3%',exact=True).wait_for()
    choose('Version','6')
    page.get_by_text('35.7%',exact=True).first.wait_for()
    choose('Dataset','conversation')
    choose('Category','Content')
    assert '18 checks' in page.locator('.cards').inner_text()
    button('Reset filters').click()
    page.locator('.bar').nth(1).click()
    assert 'Visual' in page.locator('#readout').inner_text()
    button('Model metrics').click()
    assert '1.000' in page.locator('.cards').inner_text()
    choose('Version','6')
    assert '0.608' in page.locator('.cards').inner_text()
    button('Reset filters').click()
    button('Error explorer').click()
    button('Next').click()
    page.get_by_label('Search errors').fill('E0001')
    button('Inspect →').first.click()
    page.get_by_text('Expected',exact=False).last.wait_for()
    button('Close dialog').click()
    with page.expect_download() as d:
        button('Export CSV').click()
    with d.value.path().open(encoding='utf-8-sig') as f:
        assert len(list(csv.DictReader(f)))==1
    button('Simulation').click()
    assert '10,000' in page.locator('.cards').inner_text()
    choose('Count','Unique briefs')
    assert '5,000' in page.locator('.cards').inner_text()
    choose('Language','Hinglish')
    assert '500' in page.locator('.cards').inner_text()
    choose('Rating','1')
    page.get_by_text('No matching simulation rows').wait_for()
    button('Clear filters').click()
    for width in [390,1280]:
        page.set_viewport_size({'width':width,'height':850})
        for i in range(6):
            page.locator('nav button').nth(i).click()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,i)
    print("PASS: navigation, filters, chart, confusion matrix, search, pagination, pop-up, CSV, empty state, mobile and desktop",flush=True)


def main():
    with tempfile.TemporaryDirectory() as temp,sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
        page=browser.new_page(accept_downloads=True)
        errors=[]
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.set_default_timeout(6000)
        page.goto(Path("public/BriefReady-dashboard.html").resolve().as_uri())
        exercise(page)
        assert not errors,errors
        token=secrets.token_hex(32)
        env=dict(os.environ,BRIEFREADY_OPERATOR_KEY=token,BR8_TEMP=temp)
        boot="""import os,uvicorn
from pathlib import Path
from backend import learning as q
q.HOME=Path(os.environ['BR8_TEMP'])
from backend.main import app,get_pipeline
engine=get_pipeline()
for word in ['shelf','locker']:
    text='Build a website for the community library. The display must show '+word+' numbers.'
    form=q.Correction(request=text,analysis_id=q.analysis_id(text,engine.dl_verifier.version),
        finding_id='omitted',quote=word+' numbers',corrected='confirmed',consent=True,reason='Synthetic test only')
    q.submit(engine,form,origin='synthetic_test')
uvicorn.run(app,host='127.0.0.1',port=8000,log_level='warning')"""
        api=subprocess.Popen([sys.executable,'-c',boot],env=env)
        ui=subprocess.Popen(['node','node_modules/next/dist/bin/next','start','-H','127.0.0.1','-p','3188'])
        try:
            ready('http://127.0.0.1:8000/api/health')
            ready('http://127.0.0.1:3188/')
            assert api.poll() is None and ui.poll() is None
            page.goto('http://127.0.0.1:3188/',wait_until='networkidle')
            page.get_by_role('link',name='Analytics').click()
            button=lambda s:page.get_by_role('button',name=s,exact=True)
            button("Review queue").click()
            page.get_by_label('Operator key').fill(token)
            button('Unlock').click()
            for cmd in ['Reject','Approve for training']:
                button('Review').first.click()
                page.get_by_label('Reviewer',exact=True).fill('Synthetic QA')
                page.get_by_label('Decision reason').fill('Temporary fixture only')
                button(cmd).click()
                page.locator('dialog').wait_for(state='hidden')
            page.get_by_text('No pending corrections.',exact=False).wait_for()
            print("PASS: navigation from home, authenticated review, rejection and approval",flush=True)
            button('Model registry').click()
            button('Train candidate').click()
            button('Confirm train').click()
            page.locator('dialog').wait_for(state='hidden',timeout=90000)
            page.locator('tbody').first.locator('tr').first.wait_for()
            button('Restore Phase 6').click()
            button('Confirm rollback').click()
            page.locator('dialog').wait_for(state='hidden')
            button('Lock').click()
            page.get_by_label('Operator key').wait_for()
            assert not errors,errors
            print('PASS: training, registry, restore and lock in temporary storage')
        finally:
            browser.close()
            for proc in (ui,api):
                proc.terminate()
                proc.wait(timeout=10)


if __name__=='__main__':
    main()
