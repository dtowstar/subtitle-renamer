# -*- coding: utf-8 -*-
"""產生 icon.ico：藍紫底的影片畫面＋黃色字幕條＋橘色同步箭頭徽章。"""
from PIL import Image, ImageDraw

S = 1024  # 以大尺寸繪製再縮小，邊緣較平滑


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw():
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 背景：圓角方塊＋直向漸層
    grad = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(grad)
    top, bottom = (99, 102, 241), (37, 99, 235)
    for y in range(S):
        gd.line([(0, y), (S, y)], fill=lerp(top, bottom, y / S) + (255,))
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([40, 40, S - 40, S - 40], radius=200, fill=255)
    img.paste(grad, (0, 0), mask)

    d = ImageDraw.Draw(img)
    # 影片畫面
    d.rounded_rectangle([150, 210, 874, 720], radius=60, fill=(255, 255, 255, 255))
    d.rounded_rectangle([190, 250, 834, 680], radius=36, fill=(30, 41, 59, 255))
    # 播放鍵
    d.polygon([(450, 330), (450, 520), (610, 425)], fill=(255, 255, 255, 255))
    # 字幕條
    d.rounded_rectangle([260, 570, 764, 610], radius=20, fill=(250, 204, 21, 255))
    d.rounded_rectangle([340, 630, 684, 660], radius=15, fill=(250, 204, 21, 255))
    # 底部底座
    d.rounded_rectangle([420, 740, 604, 790], radius=25, fill=(255, 255, 255, 230))

    # 右下角同步（改名）徽章
    cx, cy, r = 780, 780, 170
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(249, 115, 22, 255),
              outline=(255, 255, 255, 255), width=24)
    w = 34
    ar = 90
    d.arc([cx - ar, cy - ar, cx + ar, cy + ar], start=200, end=340, fill="white", width=w)
    d.arc([cx - ar, cy - ar, cx + ar, cy + ar], start=20, end=160, fill="white", width=w)
    # 箭頭尖端
    d.polygon([(cx + 62, cy - 100), (cx + 130, cy - 25), (cx + 40, cy - 20)], fill="white")
    d.polygon([(cx - 62, cy + 100), (cx - 130, cy + 25), (cx - 40, cy + 20)], fill="white")
    return img


if __name__ == "__main__":
    big = draw()
    big.resize((256, 256), Image.LANCZOS).save("icon.png")
    big.save("icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("ok")
