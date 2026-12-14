import os, pathlib, urllib.request, urllib.error, json, base64, io, hashlib
from PIL import Image, ImageDraw, ImageFont, ImageOps
out=pathlib.Path("artifacts/naver/2026-12-14-ai-glasses-v6");out.mkdir(parents=True,exist_ok=True)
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
prompt="A single premium real-world product still-life photograph of TWO distinct generic black camera smart eyeglasses resting naturally on a warm ivory matte stone tabletop, no people, no hands, no faces. Square composition. One pair is foreground in three-quarter view, the other behind at a different angle with folded temples, both clearly separated, each with exactly two clear lenses, plausible bridge and exactly two temple arms. Subtle small camera at the outer temple of each frame, restrained realistic glass reflections, black acetate texture and believable metal hinge detail. True physical proportions and natural soft side daylight from a large window, soft contact shadows on the tabletop, understated elegant Korean technology magazine editorial photography, neutral ivory and charcoal colour palette, no CGI gloss, no floating objects, no dramatic artificial effects. Keep both complete glasses in the upper-middle 65 percent of the square, leave a clean upper-left corner and bottom quarter for editorial text added later. No letters, typography, fake brand logos, trademarks, labels, watermark, boxes or other accessories. Generic illustrative camera eyewear concepts, NOT specific branded models."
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
    logo.thumbnail((310,110),Image.Resampling.LANCZOS)
    overlay=Image.new("RGBA",photo.size,(0,0,0,0));d=ImageDraw.Draw(overlay)
    d.rounded_rectangle((40,40,365,165),radius=15,fill=(255,255,255,220))
    overlay.alpha_composite(logo,(48,40+(125-logo.height)//2))
    for y in range(980,1448):
        alpha=int(220*(y-980)/468)
        d.line((0,y,1448,y),fill=(12,24,45,alpha),width=1)
    photo=Image.alpha_composite(photo.convert("RGBA"),overlay)
    d=ImageDraw.Draw(photo)
    fontpath="/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
    regular="/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
    f=lambda s:ImageFont.truetype(fontpath,s,index=1)
    d.text((58,1072),"삼성 AI 안경",font=f(78),fill="#FFFFFF",stroke_width=1,stroke_fill="#FFFFFF")
    d.text((58,1170),"65만원 vs 40만원대",font=f(65),fill="#F7D17D")
    d.text((60,1265),"AI 안경 4종 구매 비교",font=f(44),fill="#FFFFFF")

    dest=out/"naver-ai-glasses-cover-v6.jpg";photo.convert("RGB").save(dest,quality=93,subsampling=0,optimize=True)
    record(status="ready_for_visual_review",calls=1,image=dest.as_posix(),width=1448,height=1448,sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),logo="assets/smartchoice365-brand-logo-v1.png")
except urllib.error.HTTPError as e:
    record(status="blocked",reason="free_quota_or_rate_limit" if e.code==429 else "http_"+str(e.code),calls=1)
except Exception as e:
    record(status="failed",reason=type(e).__name__,calls=1)
