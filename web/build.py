"""Build the public converter and an example from the Python reader."""
from pathlib import Path
import sys,subprocess,json,shutil
root=Path(__file__).resolve().parents[1]
out=root/'dist'
out.mkdir(exist_ok=True)
(root/'build').mkdir(exist_ok=True)
def run(script,*args):
    subprocess.run([sys.executable,str(root/'scripts'/script),*args],check=True)
run('parse_book.py','--input',root/'examples/lighthouse.txt','--title','局外的灯塔','--body','--output',root/'build/sample.json')
run('render_html.py','--brief',root/'build/sample.json','--mode','custom','--theme','blue','--output',out/'sample.html')
html=(out/'sample.html').read_text(encoding='utf8')
head,tail=html.split('<script id="book-data" type="application/json">')
data,end=tail.split('</script>',1)
parts=[head.split('<title>')[0]+'<title>',head.split('</title>',1)[1],json.loads(data),end]
(out/'reader.js').write_text('const reader='+json.dumps(parts,ensure_ascii=False),encoding='utf8')
for name in ['index.html','convert.js']:
    shutil.copy(root/'web'/name,out/name)
lib=root/'node_modules/jszip'
if (lib/'dist/jszip.min.js').exists():
    shutil.copy(lib/'dist/jszip.min.js',out)
    shutil.copy(lib/'LICENSE.markdown',out/'JSZip-LICENSE.txt')
