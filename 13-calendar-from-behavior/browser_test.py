"""Optional local UI regression test. Requires Playwright and Chromium."""
from pathlib import Path
import shutil
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which("chromium"),headless=True)
    for width in (1100,390,320):
        tab=browser.new_page(viewport={'width':width,'height':920},offline=True)
        errors=[]
        tab.on('pageerror',lambda e: errors.append(str(e)))
        tab.set_content(Path('kalendar.html').read_text())
        tab.screenshot(path='/tmp/agenda'+str(width)+'.png')
        assert tab.locator('#dots span').count()==46,errors
        assert tab.locator('tbody tr').count()==6
        tab.click('#stripe')
        tab.click('#tick')
        assert tab.locator('#rows .count').all_text_contents()==['8','1','1']
        tab.click('#empty')
        tab.click('#tick')
        assert tab.locator('#rows .count').all_text_contents()==['0','0','0']
        tab.click('#slots button:first-child')
        assert 'Obsazeno' in tab.locator('#led').inner_text()
        tab.click('#more summary')
        tab.click('section:nth-child(2) summary')
        tab.select_option('select',index=45)
        assert tab.evaluate('document.documentElement.scrollWidth <= innerWidth')
        assert tab.evaluate('''() => {
          for (let n=0;n<256;n++) for(let a=0;a<9;a++){
            reset(n);step(a);
            if(x!==(a===8?forward(n):n^(1<<a))) return false;
            if(dist(last.gated,current().gated)!==Number(n!==x)) return false;
            if(a===8 && dist(last.tuned,current().tuned)!==Number(n!==x))return false;
          }
          return true;
        }''')
        assert not errors,errors
        print(width,'ok')
        tab.close()
    browser.close()
