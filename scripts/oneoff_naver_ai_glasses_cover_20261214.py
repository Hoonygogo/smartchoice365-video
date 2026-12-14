import os, pathlib, urllib.request, urllib.error, json, base64, io, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageOps
out=pathlib.Path("artifacts/naver/2026-12-14-ai-glasses");out.mkdir(parents=True,exist_ok=True)
status=out/"result.json"
if status.exists():
    print("ALREADY_PROCESSED_NO_RETRY");raise SystemExit(0)
def record(**kw):
    status.write_text(json.dumps(dict(provider="Cloudflare Workers AI",model="@cf/black-forest-labs/flux-1-schnell",paidFallback=False,**kw),indent=2)+"\n")
if os.getenv("CLOUDFLARE_WORKERS_FREE_CONFIRMED")!="true":
    record(status="blocked",reason="free_plan_not_confirmed",calls=0);raise SystemExit(0)
account=os.getenv("CLOUDFLARE_ACCOUNT_ID","")
token=os.getenv("CLOUDFLARE_AI_TOKEN","")
if not account or not token:
    record(status="blocked",reason="credentials_missing",calls=0);raise SystemExit(0)
prompt="Photorealistic editorial fashion technology lifestyle photograph, square composition. Stylish adult Korean woman in her late twenties in a light neutral winter coat wearing a generic elegant black thick-frame camera smart glasses, natural relaxed expression, three-quarter portrait, beautiful realistic eyes visible behind clear lenses, subtle camera on temple, natural daylight in modern Seoul cafe, creamy ivory neutral background, authentic skin texture, realistic anatomy and eyewear geometry, sophisticated premium magazine photography, subject on right half, left side softly lit with uncluttered space, no additional glasses, no writing, no brand logos, no trademarks, no artificial holograms, no projected display, no watermarks. Generic concept illustration not a real product model."
url="https://api.cloudflare.com/client/v4/accounts/"+account+"/ai/run/@cf/black-forest-labs/flux-1-schnell"
req=urllib.request.Request(url,data=json.dumps({"prompt":prompt,"steps":4}).encode(),headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"},method="POST")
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
    logo.thumbnail((410,145),Image.Resampling.LANCZOS)
    overlay=Image.new("RGBA",photo.size,(0,0,0,0));d=ImageDraw.Draw(overlay)
    d.rounded_rectangle((45,45,475,205),radius=20,fill=(255,255,255,224))
    overlay.alpha_composite(logo,(65,45+(160-logo.height)//2))
    for y in range(850,1448):
        alpha=int(220*(y-850)/598)
        d.line((0,y,1448,y),fill=(12,24,45,alpha),width=1)
    photo=Image.alpha_composite(photo.convert("RGBA"),overlay)
    d=ImageDraw.Draw(photo)
    fontpath="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    regular="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    f=lambda s:ImageFont.truetype(fontpath,s,index=1)
    d.text((64,995),"삼성 AI 안경",font=f(94),fill="#FFFFFF",stroke_width=1,stroke_fill="#FFFFFF")
    d.text((64,1115),"65만원 vs 40만원대",font=f(79),fill="#F7D17D")
    d.text((66,1234),"AI 안경 4종 구매 비교",font=f(51),fill="#FFFFFF")
    d.text((67,1372),"연출 이미지 · 실제 제품 사진 아님",font=ImageFont.truetype(regular,28,index=1),fill="#FFFFFF")
    dest=out/"naver-ai-glasses-cover.jpg";photo.convert("RGB").save(dest,quality=93,subsampling=0,optimize=True)
    record(status="ready_for_visual_review",calls=1,image=dest.as_posix(),width=1448,height=1448,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),logo="assets/smartchoice365-brand-logo-v1.png")
except urllib.error.HTTPError as e:
    record(status="blocked",reason="free_quota_or_rate_limit" if e.code==429 else "http_"+str(e.code),calls=1)
except Exception as e:
    record(status="failed",reason=type(e).__name__,calls=1)
