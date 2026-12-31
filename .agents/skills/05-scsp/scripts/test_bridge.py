"""Local-only AutoDL and H3 contract smoke test. No project assets or tokens."""
import contextlib, json, os, sys, tempfile, threading, unittest, subprocess
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch
import u08
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'01-qiangjiqi/scripts'))
import retry_until_available as autodl

SOURCE="""## 场01 门口
|编号|自然预估时长|使用素材|第一帧画面|画面演变|景别|机位与角度|构图与焦点|光影|运镜|声音|表演与台词|人物站位与调度|情绪与表情|剪辑切点|
|01|约6秒|R01|空玄关|光斑移动|中景|侧面平视|柜角居左|窗光|固定|风|无人|无人|无人|光停时切|
"""
PLAN="""上传表版本：1
|组号|源镜及区间|正戏秒数|生成秒数|出词状态|交付状态|
|01A|01|6|6|就绪|已复核|
### 生成组 01A｜门口｜生成总秒数6秒
- 生成模式：Ref2VA
- `h3_提示词/01A_测试.md`
- 出向不挂尾镜
""" + SOURCE.split('\n',1)[1].replace('编号|自然预估时长','源镜号|组内正戏时间').replace('约6秒','0–6秒') + """
#### 本组完整上传素材表
|上传编号|素材编号|文件（相对场稿）|用途|来源|
|---|---|---|---|---|
|Picture 1|R01|`../资产/玄关.png`|场景参考|导演指定|
"""
MD="""# 场01 01A 测试
- 生成模式：Ref2VA
- 总时长：6 秒
- 画幅：16:9

## 素材上传顺序
| 标签 | 路径 | 用途 |
|---|---|---|
| Picture 1 | `../资产/玄关.png` | 场景参考 |

## 提示词
```text
subject_definitions:
<Subject 1> is the empty apartment entrance in <Picture 1>, with a wooden shoe cabinet near the door.

summary:
[reference generation] A 6 seconds live-action shot of afternoon light moving across an empty apartment entrance.

retention_analysis:
<Subject 1>: fully_preserved - Maintain the doorway and cabinet positions.

detailed_description:
[Shot 1] A static eye-level 35mm medium shot frames <Subject 1>. The corner of the cabinet stays sharp on the left. A patch of warm daylight moves slowly across the floor and stops by the threshold.

overall_soundscape:
No background music throughout. A faint breeze outside the window.

non_diegetic_music:
N/A
```
"""

class Bridge(unittest.TestCase):
    def test_flow(self):
        import cv2, numpy as np, imageio_ffmpeg
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
            root=Path(tmp)
            for n in ('docs','h3_提示词','资产'):
                (root/n).mkdir()
            (root/'docs/H3导演思考.md').write_text(SOURCE)
            (root/'docs/场01_H3最终导演思考.md').write_text(PLAN)
            md=root/'h3_提示词/01A_测试.md'
            md.write_text(MD)
            asset=root/'资产/玄关.png'
            cv2.imwrite(str(asset), np.zeros((32,32,3),np.uint8))
            video=root/'mock.mp4'
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-loglevel','error','-f','lavfi','-i','color=gray:s=160x90:r=4:d=6','-c:v','libx264',str(video)],check=True)
            calls=[]
            class Panel(BaseHTTPRequestHandler):
                def log_message(self,*a): pass
                def respond(self, data):
                    data=data if isinstance(data,bytes) else json.dumps(data).encode()
                    self.send_response(200)
                    self.send_header('Content-Length',str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                def do_GET(self):
                    calls.append(self.path)
                    if self.path=='/api/comfy/status': self.respond({'running':True})
                    elif self.path=='/out.mp4': self.respond(video.read_bytes())
                    elif self.path.startswith('/api/workflow/result?'):
                        self.respond({'pending':True} if calls.count(self.path)==1 else {'pending':False,'success':True,'results':[{'url':'/out.mp4'}]})
                    else: self.respond({'task':{'status':'running'}})
                def do_POST(self):
                    calls.append(self.path)
                    body=self.rfile.read(int(self.headers['Content-Length']))
                    if self.path=='/api/comfy/upload/file': self.respond({'name':'input.png'})
                    elif self.path=='/api/workflow/generate':
                        values=json.loads(body)['input_values']
                        assert values['seconds']==6 and values['ref_image_0']=='input.png'
                        self.respond({'success':True,'prompt_id':'offline1','resolved_inputs':{'ref_image_0':'input.png'}})
                    else: self.send_error(404)
                def do_PATCH(self): self.respond({})
            server=ThreadingHTTPServer(('127.0.0.1',0),Panel)
            stack.callback(server.server_close)
            threading.Thread(target=server.serve_forever,daemon=True).start()
            stack.callback(server.shutdown)
            url='http://127.0.0.1:'+str(server.server_port)
            stack.enter_context(patch.dict(os.environ,HOME=tmp,AUTODL_TOKEN='offline',NO_PROXY='127.0.0.1',no_proxy='127.0.0.1'))
            stack.enter_context(patch.object(autodl,'ROOT',root))
            stack.enter_context(patch.object(autodl,'ENDPOINTS',root/'mock.json'))
            stack.enter_context(patch.object(autodl,'list_instances',return_value=[dict(uuid='new',status='running')]))
            stack.enter_context(patch.object(autodl,'running_url',return_value=url))
            stack.enter_context(patch.object(u08,'MACHINE_STATE',str(root/'state.json')))
            run=subprocess.run
            def local(cmd,**kw):
                if 'retry_until_available.py' not in str(cmd): return run(cmd,**kw)
                import io
                buf=io.StringIO()
                with patch.object(sys,'argv',cmd[2:]),contextlib.redirect_stdout(buf):
                    autodl.main()
                return subprocess.CompletedProcess(cmd,0,buf.getvalue())
            stack.enter_context(patch.object(subprocess,'run',side_effect=local))
            argv=['u08.py','--account','@env','--instance','new','run','--md',str(md),'--interval','0.01','--no-auto-free']
            with patch.object(sys,'argv',argv+['--dry-run']): u08.main()
            self.assertEqual(calls,[])
            with patch.object(sys,'argv',argv), patch.object(autodl,'list_instances',return_value=[]),self.assertRaises(SystemExit):
                u08.main()
            self.assertEqual(calls,[])
            with patch.object(sys,'argv',argv): u08.main()
            files=list((root/'视频').glob('*.mp4'))
            self.assertEqual(len(files),1)
            self.assertEqual(files[0].read_bytes(),video.read_bytes())
            self.assertEqual(calls.count('/api/workflow/generate'),1)
            self.assertIn('offline1',(root/'视频/u08_tasks.jsonl').read_text())
            asset.unlink()
            with patch.object(sys,'argv',argv),self.assertRaises(SystemExit): u08.main()
            self.assertEqual(calls.count('/api/workflow/generate'),1)

if __name__=='__main__': unittest.main()
