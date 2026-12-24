#!/usr/bin/env python3
"""Desenha as fotos de usuário prontas do Pomar (512×512 PNG, arte vetorial feita aqui, CC0).

Uso: python3 gerar-avatares.py [pasta de saída]   (padrão: avatares/ ao lado deste arquivo)
Grava também avatares/indice.json (id, nome em português e em inglês), lido por macbook-usuario.
As imagens são quadradas com o fundo inteiro: o círculo é recortado na hora de mostrar, como no macOS.
"""
import json
import math
import os
import sys
from pathlib import Path

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (QBrush, QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
                         QRadialGradient)

L = 512
C = QPointF(L / 2, L / 2)


def cor(h, a=255):
    c = QColor(h)
    c.setAlpha(a)
    return c


def fundo(p, c1, c2, angulo=135):
    a = math.radians(angulo)
    g = QLinearGradient(L / 2 - math.cos(a) * L / 2, L / 2 - math.sin(a) * L / 2,
                        L / 2 + math.cos(a) * L / 2, L / 2 + math.sin(a) * L / 2)
    g.setColorAt(0, cor(c1))
    g.setColorAt(1, cor(c2))
    p.fillRect(0, 0, L, L, g)


def sombra(p, caminho, dy=14, alfa=40):
    p.save()
    p.translate(0, dy)
    p.fillPath(caminho, cor('#000000', alfa))
    p.restore()


def radial(c, r, cen, borda, foco=None):
    g = QRadialGradient(c, r, foco or QPointF(c.x() - r * 0.35, c.y() - r * 0.4))
    g.setColorAt(0, cor(cen))
    g.setColorAt(1, cor(borda))
    return QBrush(g)


def brilho(p, x, y, w, h, alfa=110, rot=-30):
    p.save()
    p.translate(x, y)
    p.rotate(rot)
    g = QRadialGradient(QPointF(0, 0), max(w, h) / 2)
    g.setColorAt(0, cor('#ffffff', alfa))
    g.setColorAt(1, cor('#ffffff', 0))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawEllipse(QRectF(-w / 2, -h / 2, w, h))
    p.restore()


def folha(p, x, y, comp, larg, ang, c1='#5fb84a', c2='#2f7d32', nervura=True):
    p.save()
    p.translate(x, y)
    p.rotate(ang)
    f = QPainterPath()
    f.moveTo(0, 0)
    f.cubicTo(larg, -comp * 0.25, larg * 0.8, -comp * 0.8, 0, -comp)
    f.cubicTo(-larg * 0.8, -comp * 0.8, -larg, -comp * 0.25, 0, 0)
    g = QLinearGradient(-larg, 0, larg, -comp)
    g.setColorAt(0, cor(c1))
    g.setColorAt(1, cor(c2))
    p.fillPath(f, g)
    if nervura:
        p.setPen(QPen(cor('#ffffff', 70), comp * 0.03, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(0, -comp * 0.08), QPointF(0, -comp * 0.85))
    p.restore()


def caule(p, pts, larg=14, c='#6d4c2f'):
    cam = QPainterPath()
    cam.moveTo(*pts[0])
    cam.cubicTo(QPointF(*pts[1]), QPointF(*pts[2]), QPointF(*pts[3]))
    p.setPen(QPen(cor(c), larg, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawPath(cam)


# ---------------------------------------------------------------- as figuras
def maca(p):
    fundo(p, '#fff1e6', '#ffc9c2')
    f = QPainterPath()
    f.moveTo(256, 170)
    f.cubicTo(300, 130, 400, 140, 405, 250)
    f.cubicTo(410, 350, 330, 420, 290, 410)
    f.cubicTo(270, 405, 245, 405, 222, 410)
    f.cubicTo(180, 420, 100, 350, 107, 250)
    f.cubicTo(112, 140, 212, 130, 256, 170)
    sombra(p, f)
    p.fillPath(f, radial(QPointF(256, 290), 190, '#ff6b5e', '#c8102e', QPointF(200, 220)))
    brilho(p, 185, 235, 70, 120, 120, 20)
    caule(p, [(256, 175), (256, 150), (262, 125), (275, 100)], 13)
    folha(p, 268, 128, 90, 34, 55)


def pera(p):
    fundo(p, '#effbe8', '#bfe6b4')
    f = QPainterPath()
    f.moveTo(256, 120)
    f.cubicTo(300, 120, 300, 200, 320, 240)
    f.cubicTo(380, 300, 390, 420, 256, 425)
    f.cubicTo(122, 420, 132, 300, 192, 240)
    f.cubicTo(212, 200, 212, 120, 256, 120)
    sombra(p, f)
    p.fillPath(f, radial(QPointF(256, 300), 190, '#d9e86a', '#7fae2e', QPointF(220, 260)))
    brilho(p, 205, 300, 55, 110, 110, 10)
    caule(p, [(256, 125), (252, 105), (248, 92), (240, 78)], 11)
    folha(p, 250, 100, 75, 28, 70, '#7ccf5b', '#3c8f2e')


def laranja(p):
    fundo(p, '#fff4e0', '#ffd3a1')
    f = QPainterPath()
    f.addEllipse(QPointF(256, 285), 150, 145)
    sombra(p, f)
    p.fillPath(f, radial(QPointF(256, 285), 160, '#ffb547', '#f07a10', QPointF(210, 240)))
    p.setPen(Qt.NoPen)
    for i in range(70):               # poros da casca
        a = i * 2.39996
        r = 130 * math.sqrt((i + 0.5) / 70)
        p.setBrush(cor('#ffffff', 28))
        p.drawEllipse(QPointF(256 + r * math.cos(a), 285 + r * math.sin(a)), 3, 3)
    brilho(p, 205, 230, 70, 100, 110, -20)
    folha(p, 262, 142, 95, 36, 40, '#62c25a', '#2e7d32')
    caule(p, [(256, 145), (256, 138), (257, 132), (258, 126)], 12)


def cereja(p):
    fundo(p, '#fff0f3', '#ffc2d1')
    caule(p, [(190, 330), (205, 240), (240, 170), (290, 120)], 9, '#5a8f3a')
    caule(p, [(330, 345), (320, 250), (300, 170), (290, 120)], 9, '#5a8f3a')
    folha(p, 292, 122, 100, 38, 60, '#71c45a', '#2f7d32')
    for x, y in ((190, 345), (330, 360)):
        f = QPainterPath()
        f.addEllipse(QPointF(x, y), 72, 68)
        sombra(p, f, 10)
        p.fillPath(f, radial(QPointF(x, y), 80, '#ff4d6d', '#a4133c'))
        brilho(p, x - 28, y - 25, 30, 45, 140, 30)


def uva(p):
    fundo(p, '#f3edff', '#d4c4f7')
    bagos = [(196, 200), (256, 195), (316, 200), (226, 255), (286, 255), (346, 250), (166, 250),
             (196, 310), (256, 310), (316, 305), (226, 365), (286, 365), (256, 418)]
    caule(p, [(256, 185), (256, 140), (262, 120), (270, 100)], 11, '#6d4c2f')
    folha(p, 262, 140, 110, 50, -60, '#8bc34a', '#4c8c2b')
    for x, y in bagos:
        f = QPainterPath()
        f.addEllipse(QPointF(x, y), 38, 38)
        p.fillPath(f, radial(QPointF(x, y), 42, '#a78bfa', '#5b21b6'))
        brilho(p, x - 12, y - 14, 16, 22, 150, 30)


def folhas(p):
    fundo(p, '#eef6ea', '#c9dfc0', 160)
    for ang, comp, c1, c2 in ((-50, 250, '#9ccc65', '#558b2f'), (50, 250, '#81c784', '#2e7d32'),
                              (-15, 300, '#aed581', '#689f38'), (18, 290, '#66bb6a', '#1b5e20')):
        folha(p, 256, 430, comp, comp * 0.33, ang, c1, c2)


def flor(p):
    fundo(p, '#e8f4ff', '#b5d8ff')
    p.setPen(Qt.NoPen)
    for i in range(12):
        p.save()
        p.translate(256, 256)
        p.rotate(i * 30)
        f = QPainterPath()
        f.addEllipse(QRectF(-34, -190, 68, 160))
        g = QLinearGradient(0, -190, 0, -30)
        g.setColorAt(0, cor('#ffffff'))
        g.setColorAt(1, cor('#e8eef7'))
        p.fillPath(f, g)
        p.restore()
    c = QPainterPath()
    c.addEllipse(C, 62, 62)
    p.fillPath(c, radial(C, 66, '#ffe066', '#f59f00'))
    for i in range(40):
        a = i * 2.39996
        r = 55 * math.sqrt((i + 0.5) / 40)
        p.setBrush(cor('#b86e00', 90))
        p.drawEllipse(QPointF(256 + r * math.cos(a), 256 + r * math.sin(a)), 3.5, 3.5)


def girassol(p):
    fundo(p, '#dff1ff', '#8fc9f7', 90)
    p.setPen(Qt.NoPen)
    for camada, (n, comp, c1, c2) in enumerate(((16, 185, '#ffca28', '#f59f00'), (16, 160, '#ffe082', '#ffb300'))):
        for i in range(n):
            p.save()
            p.translate(256, 256)
            p.rotate(i * 360 / n + camada * 360 / n / 2)
            f = QPainterPath()
            f.moveTo(0, -60)
            f.cubicTo(30, -100, 22, -comp + 20, 0, -comp)
            f.cubicTo(-22, -comp + 20, -30, -100, 0, -60)
            g = QLinearGradient(0, -60, 0, -comp)
            g.setColorAt(0, cor(c2))
            g.setColorAt(1, cor(c1))
            p.fillPath(f, g)
            p.restore()
    c = QPainterPath()
    c.addEllipse(C, 82, 82)
    p.fillPath(c, radial(C, 86, '#8d5a2b', '#3e2312'))
    for i in range(90):
        a = i * 2.39996
        r = 76 * math.sqrt((i + 0.5) / 90)
        p.setBrush(cor('#d9a066', 80))
        p.drawEllipse(QPointF(256 + r * math.cos(a), 256 + r * math.sin(a)), 2.6, 2.6)


def gato(p):
    fundo(p, '#fff8e1', '#ffe08a')
    cab = QPainterPath()
    cab.moveTo(130, 210)
    cab.lineTo(150, 95)
    cab.lineTo(225, 165)
    cab.cubicTo(245, 160, 267, 160, 287, 165)
    cab.lineTo(362, 95)
    cab.lineTo(382, 210)
    cab.cubicTo(420, 300, 370, 410, 256, 410)
    cab.cubicTo(142, 410, 92, 300, 130, 210)
    sombra(p, cab)
    p.fillPath(cab, radial(QPointF(256, 280), 200, '#ffb74d', '#e67e22', QPointF(220, 230)))
    p.setPen(Qt.NoPen)
    for x in (163, 349):              # parte de dentro das orelhas
        o = QPainterPath()
        s = 1 if x < 256 else -1
        o.moveTo(x - s * 5, 200)
        o.lineTo(x - s * 3, 125)
        o.lineTo(x + s * 45, 172)
        p.fillPath(o, cor('#ffcdb2'))
    focinho = QPainterPath()
    focinho.addEllipse(QPointF(256, 330), 70, 50)
    p.fillPath(focinho, cor('#fff3e0'))
    for x in (205, 307):
        p.setBrush(cor('#2d3436'))
        p.drawEllipse(QPointF(x, 265), 17, 24)
        p.setBrush(cor('#ffffff'))
        p.drawEllipse(QPointF(x + 5, 256), 5, 6)
    n = QPainterPath()
    n.moveTo(240, 305)
    n.lineTo(272, 305)
    n.lineTo(256, 322)
    n.closeSubpath()
    p.fillPath(n, cor('#e17055'))
    p.setPen(QPen(cor('#8d6e63'), 4, Qt.SolidLine, Qt.RoundCap))
    for s in (-1, 1):
        for dy in (-8, 8):
            p.drawLine(QPointF(256 + s * 70, 330 + dy), QPointF(256 + s * 140, 322 + dy * 2.2))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(226, 315, 30, 26), 200 * 16, 140 * 16)
    p.drawArc(QRectF(256, 315, 30, 26), 200 * 16, 140 * 16)


def coruja(p):
    fundo(p, '#e0f7f4', '#9ad9cf')
    corpo = QPainterPath()
    corpo.addRoundedRect(QRectF(140, 120, 232, 300), 116, 116)
    orelhas = QPainterPath()
    orelhas.moveTo(150, 175)
    orelhas.lineTo(165, 95)
    orelhas.lineTo(220, 140)
    orelhas.moveTo(362, 175)
    orelhas.lineTo(347, 95)
    orelhas.lineTo(292, 140)
    corpo = corpo.united(orelhas)
    sombra(p, corpo)
    p.fillPath(corpo, radial(QPointF(256, 260), 220, '#a1887f', '#5d4037'))
    barriga = QPainterPath()
    barriga.addEllipse(QPointF(256, 335), 80, 78)
    p.fillPath(barriga, cor('#d7ccc8'))
    p.setPen(QPen(cor('#a1887f'), 5, Qt.SolidLine, Qt.RoundCap))
    for y in (310, 340, 370):
        for x in (226, 256, 286):
            p.drawArc(QRectF(x - 12, y - 8, 24, 16), 200 * 16, 140 * 16)
    p.setPen(Qt.NoPen)
    for x in (206, 306):
        p.setBrush(cor('#ffffff'))
        p.drawEllipse(QPointF(x, 220), 46, 46)
        p.setBrush(cor('#ffb300'))
        p.drawEllipse(QPointF(x, 222), 26, 26)
        p.setBrush(cor('#212121'))
        p.drawEllipse(QPointF(x, 222), 14, 14)
        p.setBrush(cor('#ffffff'))
        p.drawEllipse(QPointF(x + 6, 215), 5, 5)
    b = QPainterPath()
    b.moveTo(242, 262)
    b.lineTo(270, 262)
    b.lineTo(256, 290)
    b.closeSubpath()
    p.fillPath(b, cor('#ff8f00'))


def raposa(p):
    fundo(p, '#e3f2fd', '#a8d1f5')
    cab = QPainterPath()
    cab.moveTo(110, 120)
    cab.lineTo(210, 175)
    cab.lineTo(302, 175)
    cab.lineTo(402, 120)
    cab.cubicTo(410, 240, 360, 330, 256, 420)
    cab.cubicTo(152, 330, 102, 240, 110, 120)
    sombra(p, cab)
    p.fillPath(cab, radial(QPointF(256, 240), 220, '#ff9248', '#e8590c'))
    for s in (-1, 1):
        b = QPainterPath()
        b.moveTo(256, 420)
        b.cubicTo(256 + s * 30, 360, 256 + s * 120, 300, 256 + s * 150, 250)
        b.cubicTo(256 + s * 80, 270, 256 + s * 30, 300, 256, 330)
        b.closeSubpath()
        p.fillPath(b, cor('#fff4ea'))
        o = QPainterPath()
        o.moveTo(256 + s * 140, 145)
        o.lineTo(256 + s * 100, 165)
        o.lineTo(256 + s * 132, 190)
        p.fillPath(o, cor('#5d2c0c'))
    p.setPen(Qt.NoPen)
    for x in (205, 307):
        p.setBrush(cor('#2d1b0f'))
        p.drawEllipse(QPointF(x, 255), 14, 18)
        p.setBrush(cor('#ffffff'))
        p.drawEllipse(QPointF(x + 4, 249), 4, 5)
    p.setBrush(cor('#2d1b0f'))
    p.drawEllipse(QPointF(256, 395), 20, 14)


def peixe(p):
    fundo(p, '#e0fbff', '#7fd6e8', 100)
    p.setPen(Qt.NoPen)
    for x, y, r in ((120, 140, 14), (150, 95, 9), (390, 120, 11), (420, 400, 8)):
        p.setBrush(cor('#ffffff', 120))
        p.drawEllipse(QPointF(x, y), r, r)
    corpo = QPainterPath()
    corpo.moveTo(120, 260)
    corpo.cubicTo(170, 150, 330, 150, 380, 260)
    corpo.cubicTo(330, 370, 170, 370, 120, 260)
    cauda = QPainterPath()
    cauda.moveTo(360, 260)
    cauda.lineTo(450, 180)
    cauda.cubicTo(430, 240, 430, 280, 450, 340)
    cauda.closeSubpath()
    peixe_ = corpo.united(cauda)
    sombra(p, peixe_)
    g = QLinearGradient(120, 180, 380, 340)
    g.setColorAt(0, cor('#ffd166'))
    g.setColorAt(1, cor('#ef476f'))
    p.fillPath(peixe_, g)
    p.setPen(QPen(cor('#ffffff', 90), 6, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    for x in (230, 270, 310):
        p.drawArc(QRectF(x - 40, 200, 50, 120), -60 * 16, 120 * 16)
    p.setPen(Qt.NoPen)
    p.setBrush(cor('#ffffff'))
    p.drawEllipse(QPointF(175, 245), 18, 18)
    p.setBrush(cor('#1d3557'))
    p.drawEllipse(QPointF(178, 245), 9, 9)


def borboleta(p):
    fundo(p, '#f6edff', '#d0b8f5')
    for s in (-1, 1):
        sup = QPainterPath()
        sup.moveTo(256, 250)
        sup.cubicTo(256 + s * 60, 120, 256 + s * 200, 80, 256 + s * 190, 200)
        sup.cubicTo(256 + s * 185, 260, 256 + s * 100, 270, 256, 255)
        inf = QPainterPath()
        inf.moveTo(256, 260)
        inf.cubicTo(256 + s * 130, 260, 256 + s * 170, 330, 256 + s * 120, 380)
        inf.cubicTo(256 + s * 80, 420, 256 + s * 30, 360, 256, 270)
        for f, c1, c2 in ((sup, '#7b61ff', '#c77dff'), (inf, '#ff7eb6', '#ffb3c6')):
            g = QLinearGradient(256, 250, 256 + s * 190, 150)
            g.setColorAt(0, cor(c1))
            g.setColorAt(1, cor(c2))
            p.fillPath(f, g)
        p.setPen(Qt.NoPen)
        p.setBrush(cor('#ffffff', 150))
        p.drawEllipse(QPointF(256 + s * 140, 180), 22, 22)
        p.drawEllipse(QPointF(256 + s * 115, 340), 14, 14)
    corpo = QPainterPath()
    corpo.addRoundedRect(QRectF(244, 175, 24, 200), 12, 12)
    p.fillPath(corpo, cor('#3d2c5e'))
    p.setPen(QPen(cor('#3d2c5e'), 5, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(200, 110, 60, 90), 20 * 16, 70 * 16)
    p.drawArc(QRectF(252, 110, 60, 90), 90 * 16, 70 * 16)


def ondas(p):
    fundo(p, '#1e3a8a', '#0ea5e9', 120)
    for i, (c1, c2) in enumerate((('#60a5fa', '#a78bfa'), ('#38bdf8', '#818cf8'), ('#e0f2fe', '#c4b5fd'))):
        f = QPainterPath()
        y0 = 250 + i * 70
        f.moveTo(0, y0)
        f.cubicTo(150, y0 - 120, 330, y0 + 90, 512, y0 - 60)
        f.lineTo(512, 512)
        f.lineTo(0, 512)
        f.closeSubpath()
        g = QLinearGradient(0, y0 - 100, 512, y0 + 100)
        g.setColorAt(0, cor(c1, 210))
        g.setColorAt(1, cor(c2, 210))
        p.fillPath(f, g)


def circulos(p):
    fundo(p, '#fef3c7', '#fbcfe8', 45)
    p.setPen(Qt.NoPen)
    for x, y, r, c in ((200, 210, 130, '#f472b6'), (320, 220, 120, '#60a5fa'), (260, 320, 125, '#fbbf24')):
        p.setBrush(radial(QPointF(x, y), r, '#ffffff', c, QPointF(x - r * 0.4, y - r * 0.4)))
        p.setOpacity(0.72)
        p.drawEllipse(QPointF(x, y), r, r)
    p.setOpacity(1)


def arvore(p):
    g = QLinearGradient(0, 0, 0, L)
    g.setColorAt(0, cor('#ffd6a5'))
    g.setColorAt(0.6, cor('#ffadad'))
    g.setColorAt(1, cor('#c9a0dc'))
    p.fillRect(0, 0, L, L, g)
    p.setPen(Qt.NoPen)
    p.setBrush(cor('#fff3b0', 230))
    p.drawEllipse(QPointF(370, 150), 52, 52)
    chao = QPainterPath()
    chao.moveTo(0, 420)
    chao.cubicTo(150, 380, 360, 380, 512, 420)
    chao.lineTo(512, 512)
    chao.lineTo(0, 512)
    p.fillPath(chao, cor('#6a994e'))
    tronco = QPainterPath()
    tronco.moveTo(240, 400)
    tronco.cubicTo(245, 330, 240, 300, 225, 260)
    tronco.lineTo(250, 270)
    tronco.cubicTo(256, 250, 262, 250, 268, 270)
    tronco.lineTo(292, 255)
    tronco.cubicTo(275, 300, 270, 330, 274, 400)
    p.fillPath(tronco, cor('#7f5539'))
    copa = QPainterPath()
    copa.setFillRule(Qt.WindingFill)
    for x, y, r in ((200, 220, 70), (256, 180, 85), (315, 220, 70), (230, 260, 60), (290, 262, 60)):
        copa.addEllipse(QPointF(x, y), r, r)
    copa = copa.simplified()
    p.fillPath(copa, radial(QPointF(256, 210), 150, '#90be6d', '#386641'))
    for x, y in ((205, 215), (262, 160), (318, 230), (245, 265), (290, 200), (225, 175)):
        p.setBrush(cor('#e63946'))
        p.drawEllipse(QPointF(x, y), 13, 13)
        p.setBrush(cor('#ffffff', 130))
        p.drawEllipse(QPointF(x - 4, y - 4), 4, 4)


AVATARES = [
    ('maca', 'Maçã', 'Apple', maca), ('pera', 'Pera', 'Pear', pera), ('laranja', 'Laranja', 'Orange', laranja),
    ('cereja', 'Cereja', 'Cherry', cereja), ('uva', 'Uva', 'Grapes', uva), ('folhas', 'Folhas', 'Leaves', folhas),
    ('flor', 'Margarida', 'Daisy', flor), ('girassol', 'Girassol', 'Sunflower', girassol),
    ('gato', 'Gato', 'Cat', gato), ('coruja', 'Coruja', 'Owl', coruja), ('raposa', 'Raposa', 'Fox', raposa),
    ('peixe', 'Peixe', 'Fish', peixe), ('borboleta', 'Borboleta', 'Butterfly', borboleta),
    ('ondas', 'Ondas', 'Waves', ondas), ('circulos', 'Círculos', 'Circles', circulos),
    ('pomar', 'Pomar', 'Orchard', arvore),
]


def main():
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    saida = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent / 'avatares'
    saida.mkdir(parents=True, exist_ok=True)
    indice = []
    for ident, nome, en, f in AVATARES:
        img = QImage(L, L, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        f(p)
        p.end()
        img.convertToFormat(QImage.Format_RGB32).save(str(saida / f'{ident}.png'), 'PNG')
        indice.append({'id': ident, 'nome': nome, 'en': en, 'arquivo': f'{ident}.png'})
    (saida / 'indice.json').write_text(json.dumps({'licenca': 'CC0 1.0 (desenhadas por gerar-avatares.py)',
                                                   'avatares': indice}, ensure_ascii=False, indent=1) + '\n')
    print(f'{len(indice)} avatares em {saida}')
    del app


if __name__ == '__main__':
    main()
