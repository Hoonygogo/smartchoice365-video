import os, pathlib, urllib.request, urllib.error, json, base64, io, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageOps
out=pathlib.Path("artifacts/naver/2026-12-14-ai-glasses-v5");out.mkdir(parents=True,exist_ok=True)
status=out/"result.json"
if status.exists():
    print("ALREADY_PROCESSED_NO_RETRY");raise SystemExit(0)
def record(**kw):
    status.write_text(json.dumps(dict(provider="Cloudflare Workers AI",model="@cf/black-forest-labs/flux-2-klein-4b",paidFallback=False,**kw),indent=2)+"\n")
if os.getenv("CLOUDFLARE_WORKERS_FREE_CONFIRMED")!="true":
    record(status="blocked",reason="free_plan_not_confirmed",calls=0);raise SystemExit(0)
account=os.getenv("CLOUDFLARE_ACCOUNT_ID","")
token=os.getenv("CLOUDFLARE_AI_TOKEN","")
if not account or not token:
    record(status="blocked",reason="credentials_missing",calls=0);raise SystemExit(0)
prompt="Create one natural realistic photograph of the same adult woman as the supplied reference image 0. Preserve her recognizable face shape, eye shape, nose, lips, warm slight smile, hair colour and loose dark brown waves; do not substitute a different woman or make her look younger. Add elegant realistic black camera smart glasses with clear lenses, a small discreet camera at the temple and believable fit on her nose and ears. Maintain a mature, attractive and relaxed look. New scene: seated by a window in a contemporary cafe, warm neutral light, cream knit top under a tailored neutral coat, medium portrait with the entire head visible, face in upper-middle of square composition. Realistic photographic skin texture, ordinary daylight, subtle natural imperfections, no skin smoothing, no enlarged eyes, no glossy plastic appearance. No text, logos, watermarks, borders or collage. Generic eyewear rather than an exact branded model."
url="https://api.cloudflare.com/client/v4/accounts/"+account+"/ai/run/@cf/black-forest-labs/flux-2-klein-4b"
reference=pathlib.Path("artifacts/naver/2026-12-14-ai-glasses-v5/input-reference.jpg").read_bytes()
if hashlib.sha256(reference).hexdigest()!="a06f6f7a3ebeab7c9d952621d0ff9e56bfaa8ff7a9c9ba6d963599234bd0c57e":
    record(status="blocked",reason="reference_hash_mismatch",calls=0);raise SystemExit(0)
with Image.open(io.BytesIO(reference)) as im:
    im.verify()
boundary="----SC365Reference"+hashlib.sha256(os.urandom(16)).hexdigest()[:16]
payload=b""
for key,value in {"prompt":prompt,"width":1024,"height":1024}.items():
    payload+=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{key}\"\r\n\r\n{value}\r\n").encode("utf-8")
payload+=(f"--{boundary}\r\n"+'Content-Disposition: form-data; name="input_image_0"; filename="reference.jpg"\r\n'+"Content-Type: image/jpeg\r\n\r\n").encode("utf-8")
payload+=reference+b"\r\n"+(f"--{boundary}--\r\n").encode("utf-8")
req=urllib.request.Request(url,data=payload,headers={"Authorization":"Bearer "+token,"Content-Type":"multipart/form-data; boundary="+boundary},method="POST")
try:
    with urllib.request.urlopen(req,timeout=80) as resp: result=json.load(resp)
    if result.get("success") is not True: raise ValueError("unsuccessful")
    raw=base64.b64decode(result["result"]["image"],validate=True)
    with Image.open(io.BytesIO(raw)) as img: img.verify()
    with Image.open(io.BytesIO(raw)) as img:
        if min(img.size)<768: raise ValueError("small image")
        photo=ImageOps.fit(img.convert("RGB"),(1448,1448),method=Image.Resampling.LANCZOS,centering=(0.5,0.4))
    # Original approved logo is overlaid, never synthesized.
    logo=Image.open("assets/smartchoice365-brand-logo-v1.png").convert("RGBA")
    logo.thumbnail((310,110),Image.Resampling.LANCZOS)
    overlay=Image.new("RGBA",photo.size,(0,0,0,0));d=ImageDraw.Draw(overlay)
    d.rounded_rectangle((40,40,365,165),radius=15,fill=(255,255,255,220))
    overlay.alpha_composite(logo,(48,40+(125-logo.height)//2))
    for y in range(970,1448):
        alpha=int(205*(y-970)/478)
        d.line((0,y,1448,y),fill=(12,24,45,alpha),width=1)
    photo=Image.alpha_composite(photo.convert("RGBA"),overlay)
    d=ImageDraw.Draw(photo)
    fontpath="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    regular="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    f=lambda s:ImageFont.truetype(fontpath,s,index=1)
    d.text((58,1072),"삼성 AI 안경",font=f(78),fill="#FFFFFF",stroke_width=1,stroke_fill="#FFFFFF")
    d.text((58,1170),"65만원 vs 40만원대",font=f(65),fill="#F7D17D")
    d.text((60,1265),"AI 안경 4종 구매 비교",font=f(44),fill="#FFFFFF")

    dest=out/"naver-ai-glasses-cover-v5.jpg";photo.convert("RGB").save(dest,quality=93,subsampling=0,optimize=True)
    record(status="ready_for_visual_review",calls=1,referenceImageConditioningUsed=True,referenceSha256=hashlib.sha256(reference).hexdigest(),image=dest.as_posix(),width=1448,height=1448,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),logo="assets/smartchoice365-brand-logo-v1.png")
except urllib.error.HTTPError as e:
    record(status="blocked",reason="free_quota_or_rate_limit" if e.code==429 else "http_"+str(e.code),calls=1)
except Exception as e:
    record(status="failed",reason=type(e).__name__,calls=1)
