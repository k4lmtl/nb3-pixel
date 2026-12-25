"""
Bonecos de quadrúpede feitos por código, para a nb3-non-humanoid.

Adaptado de tools/build_quad_mannequins.py do repositório nb3-pixel-character-craft
(https://github.com/cayden970207/nb3-pixel-character-craft), licença MIT:

    Copyright (c) 2026 nb3-pixel-character-craft contributors

    Permission is hereby granted, free of charge, to any person obtaining a copy
    of this software and associated documentation files (the "Software"), to deal
    in the Software without restriction, including without limitation the rights
    to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
    copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions:

    The above copyright notice and this permission notice shall be included in all
    copies or substantial portions of the Software.

    THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
    FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
    AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
    LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
    OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
    SOFTWARE.

O que é do original: o esqueleto de 4 pernas com articulação (IK de 2 ossos), o desenho por elipsoides com
profundidade, o contorno e as dobras, os 4 tipos (cat_chibi, dog_shiba, teacup_piggy, fox_spirit), os ajustes de
anatomia e os ciclos parado, andar e correr de 8 quadros. O que a nb3 acrescentou: atacar, levar dano e morrer, as
direções da skill (S, E, N e a diagonal SE da folha de poses) e a saída no formato dos conjuntos de bonecos
(cards/bonecos/<corpo>.png e .json), que o rig.py já lê.

Uso:
  python3 tools/quad3d.py --out cards/bonecos                 # o conjunto do quadrúpede (dog_shiba)
  python3 tools/quad3d.py --preset fox_spirit --leg-length 0.9 --out /pasta   # outro tipo, outro corpo
  python3 tools/quad3d.py --gif /pasta/previa.gif              # prévia de todos os ciclos
"""
import argparse
import copy
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw


# Unified 4-tone neutral greyscale limb-coding palette (100% consistent with V1/V2)
COL_OUTLINE = (18, 18, 22, 255)      # #121216 Pitch Charcoal (1px closed outline + creases + eyes)
COL_LEFT    = (94, 98, 107, 255)     # #5E626B Deep Slate (animal's LEFT legs + left ear)
COL_MID     = (156, 160, 166, 255)   # #9C9FA6 Mid Grey (head + waist/belly band + tail)
COL_RIGHT   = (216, 220, 227, 255)   # #D8DCE3 Bright Silver (animal's RIGHT legs + chest/rump + right ear + snout)

PID_NONE   = 0
PID_HEAD   = 1
PID_MUZZLE = 2
PID_R_EAR  = 3
PID_L_EAR  = 4
PID_NECK   = 5
PID_CHEST  = 6
PID_WAIST  = 7
PID_RUMP   = 8
PID_RF_LEG = 9
PID_LF_LEG = 10
PID_RR_LEG = 11
PID_LR_LEG = 12
PID_TAIL   = 13

CELL = 64
PITCH_SIN = 0.4472  # true 2:1 isometric (26.565 deg)

DIRS_8 = [
    (0, "S",  0.0),
    (1, "SE", 45.0),
    (2, "E",  90.0),
    (3, "NE", 135.0),
    (4, "N",  180.0),
    (5, "NW", 225.0),
    (6, "W",  270.0),
    (7, "SW", 315.0),
]

# True 4-Beat Quadruped Walk Curves (uniform ground stance speed = zero foot sliding!)
QUAD_WALK_FWD    = [+1.00, +0.50,  0.00, -0.50, -1.00, -0.45, +0.20, +0.78]
QUAD_WALK_LIFT   = [ 0.00,  0.00,  0.00,  0.00,  0.04,  0.65,  1.00,  0.38]
FRONT_WRIST_FOLD = [ 0.00,  0.00,  0.00,  0.00,  0.15,  0.85,  1.00,  0.25]

# Playful Bounding Gallop (RUN) Curves (balanced front/rear gather with clean under-belly gap!)
QUAD_RUN_F_FWD   = [+1.00, +0.35, -0.45, -1.00, -0.70, -0.05, +0.62, +0.92]
QUAD_RUN_F_LIFT  = [ 0.10,  0.00,  0.00,  0.35,  0.95,  1.00,  0.65,  0.28]
QUAD_RUN_F_FOLD  = [ 0.00,  0.00,  0.00,  0.25,  0.85,  1.00,  0.55,  0.10]
QUAD_RUN_R_FWD   = [-0.95, -0.45, +0.30, +0.95, +0.55, -0.15, -0.78, -1.00]
QUAD_RUN_R_LIFT  = [ 0.45,  0.95,  0.65,  0.00,  0.00,  0.10,  0.55,  0.85]

SPECIES_PRESETS = {
    "cat_chibi": {
        "name": "圆润长尾萌猫",
        "en_name": "Round Fluffy Cat (cat_chibi)",
        "examples": "三花猫 · 灰白小猫 · 橘猫 · 黑猫 · 小熊猫",
        "style_note": "零犬吻部圆滚麻薯脸、宽距三角猫耳、软糯胖肚短萌猫爪、4 段优雅 J 形上翘长猫尾",
        "foot_y": 51.0,
        "chest_y": 15.2, "waist_y": 14.9, "rump_y": 15.2,
        "chest_z": 4.8,  "waist_z": -0.6, "rump_z": -6.2,
        "chest_r": [6.6, 5.8, 6.2],
        "waist_r": [6.1, 5.3, 5.6],
        "rump_r":  [6.7, 5.9, 6.3],
        "head_y": 23.6, "head_z": 8.6,
        "head_r": [8.4, 7.3, 7.6],
        "muzzle_len": 0.0,
        "muzzle_r": [0.0, 0.0, 0.0],
        "ear_x_base": 5.0, "ear_x_tip": 6.0,
        "ear_y_base": 4.4, "ear_y_tip": 9.0,
        "ear_z_base": -0.4, "ear_z_tip": -0.8,
        "ear_ra": 2.9, "ear_rb": 1.25,
        "sh_x": 4.4, "sh_y": 12.6, "sh_z": 6.4,
        "hip_x": 4.5, "hip_y": 12.8, "hip_z": -6.6,
        "ankle_y0": 2.2,
        "L1_f": 5.5, "L2_f": 5.2,
        "L1_r": 5.7, "L2_r": 5.5,
        "leg_ra_f": 2.5, "leg_rb_f": 2.0,
        "leg_ra_r": 2.9, "leg_rb_r": 2.05,
        "stride_f": 4.6, "stride_r": 4.6,
        "lift_f": 2.1, "lift_r": 2.0,
        "run_stride": 5.2, "run_lift": 3.6,
        "tail_pts": [
            [0.0, 1.4, -10.0],
            [0.0, 2.0, -14.8],
            [0.0, 6.2, -18.8],
            [0.0, 12.4, -18.2],
        ],
        "tail_r": [2.4, 2.35, 2.3, 2.05],
        "tail_wag_amp": 3.4,
    },
    "dog_shiba": {
        "name": "柴犬 / 萌犬",
        "en_name": "Cozy Dog / Shiba (dog_shiba)",
        "examples": "柴犬 · 柯基 · 萨摩耶 · 小狼狗 · 哈士奇",
        "style_note": "立体可爱犬吻部、直立尖耳、修长稳健犬腿与清晰前腕折步、上翘蓬松卷尾",
        "foot_y": 51.0,
        "chest_y": 17.6, "waist_y": 17.2, "rump_y": 17.5,
        "chest_z": 5.5,  "waist_z": -0.6, "rump_z": -7.2,
        "chest_r": [6.2, 5.3, 6.0],
        "waist_r": [5.5, 4.6, 5.5],
        "rump_r":  [6.1, 5.2, 5.9],
        "head_y": 25.8, "head_z": 10.6,
        "head_r": [7.4, 6.7, 7.2],
        "muzzle_len": 5.6,
        "muzzle_r": [4.1, 3.0, 3.8],
        "ear_x_base": 4.5, "ear_x_tip": 5.8,
        "ear_y_base": 4.4, "ear_y_tip": 9.0,
        "ear_z_base": -0.8, "ear_z_tip": -1.5,
        "ear_ra": 2.7, "ear_rb": 1.35,
        "sh_x": 4.5, "sh_y": 15.6, "sh_z": 7.4,
        "hip_x": 4.5, "hip_y": 15.8, "hip_z": -7.8,
        "ankle_y0": 2.4,
        "L1_f": 6.7, "L2_f": 6.4,
        "L1_r": 6.8, "L2_r": 6.6,
        "leg_ra_f": 2.65, "leg_rb_f": 2.05,
        "leg_ra_r": 3.1, "leg_rb_r": 2.15,
        "stride_f": 5.2, "stride_r": 5.2,
        "lift_f": 2.4, "lift_r": 2.2,
        "run_stride": 6.0, "run_lift": 4.2,
        "tail_pts": [
            [0.0, 1.8, -11.2],
            [0.0, 4.8, -15.0],
            [0.0, 7.4, -18.0],
        ],
        "tail_r": [2.8, 3.1, 2.0],
        "tail_wag_amp": 2.6,
    },
    "teacup_piggy": {
        "name": "茶杯宠物小香猪",
        "en_name": "Chibi Teacup Pet Piggy (teacup_piggy)",
        "examples": "茶杯小香猪 · 萌系小胖猪 · 短腿小仓鼠/豚鼠",
        "style_note": "圆滚大头 + 紧凑圆土豆胖肚 + 超短 5px 萌蹄 + 扁圆小猪鼻 + 前垂萌耳 + 卷曲弹簧小猪尾",
        "foot_y": 51.0,
        "chest_y": 11.6, "waist_y": 11.4, "rump_y": 11.6,
        "chest_z": 3.4,  "waist_z": -0.6, "rump_z": -4.6,
        "chest_r": [8.2, 7.2, 6.4],
        "waist_r": [8.5, 7.3, 6.2],
        "rump_r":  [8.1, 7.1, 6.4],
        "head_y": 17.6, "head_z": 7.6,
        "head_r": [8.8, 7.9, 7.8],
        "muzzle_len": 4.4,
        "muzzle_r": [3.8, 2.5, 2.1],
        "ear_x_base": 5.8, "ear_x_tip": 7.4,
        "ear_y_base": 4.8, "ear_y_tip": 6.6,
        "ear_z_base": 0.6, "ear_z_tip": 3.2,
        "ear_ra": 3.0, "ear_rb": 1.8,
        "sh_x": 4.8, "sh_y": 7.4, "sh_z": 4.4,
        "hip_x": 4.9, "hip_y": 7.5, "hip_z": -4.8,
        "ankle_y0": 2.1,
        "L1_f": 3.1, "L2_f": 2.9,
        "L1_r": 3.2, "L2_r": 3.0,
        "leg_ra_f": 2.4, "leg_rb_f": 1.85,
        "leg_ra_r": 2.6, "leg_rb_r": 1.9,
        "stride_f": 2.8, "stride_r": 2.8,
        "lift_f": 1.4, "lift_r": 1.35,
        "run_stride": 3.5, "run_lift": 2.4,
        "tail_pts": [
            [0.0, 1.2, -10.2],
            [0.0, 3.0, -13.0],
            [0.0, 4.8, -12.6],
            [0.0, 3.8, -10.8],
        ],
        "tail_r": [1.7, 1.75, 1.6, 1.35],
        "tail_wag_amp": 2.4,
    },
    "fox_spirit": {
        "name": "修长灵狐 / 小鹿",
        "en_name": "Agile Spirit Fox / Deer (fox_spirit)",
        "examples": "仙侠灵狐 · 九尾狐 · 小白鹿 · 森林狐 · 灵狼",
        "style_note": "秀气尖吻、高挑大狐耳、纤细修长灵动四足、超长蓬松曳地大狐尾",
        "foot_y": 51.0,
        "chest_y": 18.8, "waist_y": 18.4, "rump_y": 18.6,
        "chest_z": 5.8,  "waist_z": -0.6, "rump_z": -7.4,
        "chest_r": [5.5, 4.9, 5.8],
        "waist_r": [4.9, 4.2, 5.2],
        "rump_r":  [5.5, 4.9, 5.7],
        "head_y": 27.2, "head_z": 10.4,
        "head_r": [7.0, 6.2, 6.8],
        "muzzle_len": 6.2,
        "muzzle_r": [3.2, 2.4, 4.2],
        "ear_x_base": 4.2, "ear_x_tip": 6.2,
        "ear_y_base": 4.2, "ear_y_tip": 11.2,
        "ear_z_base": -0.6, "ear_z_tip": -1.4,
        "ear_ra": 2.7, "ear_rb": 1.15,
        "sh_x": 4.0, "sh_y": 16.8, "sh_z": 7.6,
        "hip_x": 4.1, "hip_y": 17.0, "hip_z": -8.0,
        "ankle_y0": 2.2,
        "L1_f": 7.5, "L2_f": 7.2,
        "L1_r": 7.6, "L2_r": 7.3,
        "leg_ra_f": 2.35, "leg_rb_f": 1.75,
        "leg_ra_r": 2.75, "leg_rb_r": 1.85,
        "stride_f": 5.4, "stride_r": 5.4,
        "lift_f": 2.4, "lift_r": 2.2,
        "run_stride": 6.4, "run_lift": 4.5,
        "tail_pts": [
            [0.0, 0.8, -11.4],
            [0.0, -0.4, -15.8],
            [0.0, 1.4, -19.8],
            [0.0, 4.6, -22.2],
        ],
        "tail_r": [2.8, 3.8, 3.6, 2.2],
        "tail_wag_amp": 3.8,
    },
}


def apply_anatomy_sliders(base_cfg, head_scale=1.0, body_length=1.0, body_chub=1.0,
                          leg_length=1.0, muzzle_scale=1.0, ear_scale=1.0, tail_scale=1.0):
    """Agent-Adaptive Parametric Morphs: cleanly scale anatomy while preserving ground contact!"""
    sp = copy.deepcopy(base_cfg)

    # 1) Leg length shift: adjust vertical hip/shoulder height cleanly from ankle_y0
    ay = sp["ankle_y0"]
    old_leg_h = sp["sh_y"] - ay
    new_leg_h = max(4.2, old_leg_h * leg_length)
    dy_leg = new_leg_h - old_leg_h

    sp["sh_y"]    += dy_leg
    sp["hip_y"]   += dy_leg
    sp["chest_y"] += dy_leg
    sp["waist_y"] += dy_leg
    sp["rump_y"]  += dy_leg
    sp["head_y"]  += dy_leg
    sp["L1_f"] *= leg_length
    sp["L2_f"] *= leg_length
    sp["L1_r"] *= leg_length
    sp["L2_r"] *= leg_length
    sp["stride_f"] *= max(0.55, min(1.35, leg_length))
    sp["stride_r"] *= max(0.55, min(1.35, leg_length))
    sp["lift_f"]   *= max(0.60, min(1.30, leg_length))
    sp["lift_r"]   *= max(0.60, min(1.30, leg_length))

    # 2) Body length (Z wheelbase)
    sp["chest_z"] *= body_length
    sp["rump_z"]  *= body_length
    sp["sh_z"]    *= body_length
    sp["hip_z"]   *= body_length
    sp["head_z"]  *= body_length
    # Shift tail base along Z to remain attached to rump
    dz_rump = sp["rump_z"] - base_cfg["rump_z"]
    for pt in sp["tail_pts"]:
        pt[2] += dz_rump

    # 3) Body chubbiness (X/Y girth)
    for k in ("chest_r", "waist_r", "rump_r"):
        sp[k][0] *= body_chub
        sp[k][1] *= body_chub
    sp["sh_x"]  *= (0.5 + 0.5 * body_chub)
    sp["hip_x"] *= (0.5 + 0.5 * body_chub)

    # 4) Head scale
    sp["head_r"] = [v * head_scale for v in sp["head_r"]]
    sp["ear_x_base"] *= head_scale
    sp["ear_x_tip"]  *= head_scale
    sp["ear_y_base"] *= head_scale
    sp["ear_y_tip"]  = sp["ear_y_base"] + (sp["ear_y_tip"] - sp["ear_y_base"]) * ear_scale
    sp["ear_ra"] *= max(0.7, min(1.3, 0.5 + 0.5 * ear_scale))
    sp["ear_rb"] *= max(0.7, min(1.3, 0.5 + 0.5 * ear_scale))

    # 5) Muzzle scale (0.0 turns any rig into a flat mochi cat face!)
    if muzzle_scale <= 0.05:
        sp["muzzle_len"] = 0.0
        sp["muzzle_r"] = [0.0, 0.0, 0.0]
    else:
        if sp["muzzle_len"] <= 0.0:
            sp["muzzle_len"] = 4.6 * muzzle_scale
            sp["muzzle_r"] = [3.8 * muzzle_scale, 2.6 * muzzle_scale, 3.0 * muzzle_scale]
        else:
            sp["muzzle_len"] *= muzzle_scale
            sp["muzzle_r"] = [v * (0.4 + 0.6 * muzzle_scale) for v in sp["muzzle_r"]]

    # 6) Tail scale (around tail root pt[0])
    if len(sp["tail_pts"]) >= 2:
        root = sp["tail_pts"][0]
        for i in range(1, len(sp["tail_pts"])):
            sp["tail_pts"][i] = [
                root[0] + (sp["tail_pts"][i][0] - root[0]) * tail_scale,
                root[1] + (sp["tail_pts"][i][1] - root[1]) * tail_scale,
                root[2] + (sp["tail_pts"][i][2] - root[2]) * tail_scale,
            ]
        sp["tail_wag_amp"] *= max(0.5, min(1.5, tail_scale))

    return sp


def local_to_world(lx, ly, lz, yaw_rad):
    sy, cy = math.sin(yaw_rad), math.cos(yaw_rad)
    return lz * sy + lx * cy, ly, lz * cy - lx * sy


def solve_2bone_ik_yz(top, paw, L1, L2, bend_dir=-1.0):
    """Exact analytic 2-bone IK in sagittal (Y, Z) plane."""
    dy = paw[1] - top[1]
    dz = paw[2] - top[2]
    d = math.hypot(dy, dz)
    max_d = (L1 + L2) * 0.992
    min_d = abs(L1 - L2) + 0.5
    if d > max_d and d > 1e-5:
        sc = max_d / d
        dy *= sc
        dz *= sc
        paw = (paw[0], top[1] + dy, top[2] + dz)
        d = max_d
    elif d < min_d:
        d = min_d
    cos_a = max(-1.0, min(1.0, (L1 * L1 + d * d - L2 * L2) / (2.0 * L1 * d)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    uy, uz = dy / d, dz / d
    py, pz = uz, -uy
    if pz * bend_dir < 0.0:
        py, pz = -py, -pz
    jy = top[1] + L1 * (uy * cos_a + py * sin_a)
    jz = top[2] + L1 * (uz * cos_a + pz * sin_a)
    jx = 0.5 * (top[0] + paw[0])
    return (jx, jy, jz), paw


# nb3: desenho direto num outro tamanho (rig.live_frame): em vez de reduzir ou ampliar o quadro de 64 pixel a pixel,
# o que borra o boneco, o corpo inteiro é desenhado já na escala RENDER_K, com o contorno de 1 pixel nesse tamanho.
# A tela ganha RENDER_PAD pixels de folga em volta; o centro e o chão ficam em pad + 32 * k e pad + foot_y * k.
RENDER_K = 1.0
RENDER_PAD = 0


class QuadPixelZCanvas:
    def __init__(self, cell=CELL, foot_y=51.0, pitch_sin=PITCH_SIN):
        k, pad = RENDER_K, RENDER_PAD
        self.k = k
        if k != 1.0 or pad:
            size = int(math.ceil(cell * k)) + 2 * pad
            self.w = self.h = size
            self.cx = pad + cell * 0.5 * k
            self.foot_y = pad + foot_y * k
            cell = size
        else:
            self.w = cell
            self.h = cell
            self.cx = cell * 0.5
            self.foot_y = foot_y
        self.psin = pitch_sin
        self.pcos = math.sqrt(1.0 - pitch_sin * pitch_sin)
        self.zbuf = np.full((cell, cell), -1e9, dtype=np.float32)
        self.pbuf = np.zeros((cell, cell), dtype=np.int16)
        self.cbuf = np.zeros((cell, cell, 4), dtype=np.uint8)

    def project(self, wx, wy, wz):
        sx = self.cx + wx
        sy = self.foot_y - wy * self.pcos + wz * self.psin
        depth = wz * self.pcos + wy * self.psin
        return sx, sy, depth

    def draw_ellipsoid(self, c_local, rx, ry, rz, yaw_rad, pid, col, z_bias=0.0):
        if self.k != 1.0:
            k = self.k
            c_local = (c_local[0] * k, c_local[1] * k, c_local[2] * k)
            rx, ry, rz, z_bias = rx * k, ry * k, rz * k, z_bias * k
        if rx <= 0.1 or ry <= 0.1 or rz <= 0.1:
            return
        wx, wy, wz = local_to_world(c_local[0], c_local[1], c_local[2], yaw_rad)
        sx0, sy0, d0 = self.project(wx, wy, wz)
        rmax = max(rx, ry, rz) + 2.0
        x0 = max(1, int(math.floor(sx0 - rmax)))
        x1 = min(self.w - 2, int(math.ceil(sx0 + rmax)))
        y0 = max(1, int(math.floor(sy0 - rmax)))
        y1 = min(self.h - 2, int(math.ceil(sy0 + rmax)))
        if x0 > x1 or y0 > y1:
            return

        sy_w, cy_w = math.sin(yaw_rad), math.cos(yaw_rad)
        vx_l = -self.pcos * sy_w
        vy_l = self.psin
        vz_l = self.pcos * cy_w
        inv_rx2, inv_ry2, inv_rz2 = 1.0 / (rx * rx), 1.0 / (ry * ry), 1.0 / (rz * rz)
        A = vx_l * vx_l * inv_rx2 + vy_l * vy_l * inv_ry2 + vz_l * vz_l * inv_rz2

        xs = (np.arange(x0, x1 + 1, dtype=np.float32) + 0.5) - sx0
        ys = (np.arange(y0, y1 + 1, dtype=np.float32) + 0.5) - sy0
        dx_s, dy_s = np.meshgrid(xs, ys)
        dwx = dx_s
        dwy = -dy_s * self.pcos
        dwz = dy_s * self.psin
        ox = dwx * cy_w - dwz * sy_w
        oy = dwy
        oz = dwx * sy_w + dwz * cy_w
        B = 2.0 * (ox * vx_l * inv_rx2 + oy * vy_l * inv_ry2 + oz * vz_l * inv_rz2)
        C = ox * ox * inv_rx2 + oy * oy * inv_ry2 + oz * oz * inv_rz2 - 1.0
        disc = B * B - 4.0 * A * C
        hit = disc >= 0.0
        if not np.any(hit):
            return
        t_hit = np.zeros_like(disc)
        t_hit[hit] = (-B[hit] + np.sqrt(disc[hit])) / (2.0 * A)
        z_hit = d0 + t_hit + z_bias
        sub_z = self.zbuf[y0:y1 + 1, x0:x1 + 1]
        upd = hit & (z_hit > sub_z)
        if np.any(upd):
            sub_z[upd] = z_hit[upd]
            self.pbuf[y0:y1 + 1, x0:x1 + 1][upd] = pid
            self.cbuf[y0:y1 + 1, x0:x1 + 1][upd] = col

    def draw_capsule(self, pa, pb, ra, rb, yaw_rad, pid, col, z_bias=0.0, steps=12):
        for i in range(steps + 1):
            u = i / float(steps)
            px = pa[0] + (pb[0] - pa[0]) * u
            py = pa[1] + (pb[1] - pa[1]) * u
            pz = pa[2] + (pb[2] - pa[2]) * u
            r = ra + (rb - ra) * u
            self.draw_ellipsoid((px, py, pz), r, r, r, yaw_rad, pid, col, z_bias=z_bias)

    def head_px(self, head_c, yaw_rad):
        """O pixel do centro da cabeça (head_c no corpo, na escala do desenho)."""
        k = self.k
        hwx, hwy, hwz = local_to_world(head_c[0] * k, head_c[1] * k, head_c[2] * k, yaw_rad)
        hsx, hsy, _ = self.project(hwx, hwy, hwz)
        return int(round(hsx - 0.5)), int(round(hsy - 0.5))

    def off(self, d):
        """Um deslocamento em pixels do desenho de 64 levado à escala do desenho."""
        return d if self.k == 1.0 else int(round(d * self.k))

    def feature(self, n):
        """O tamanho em pixels de um olho ou boca de n pixels no desenho de 64 (nunca some)."""
        return n if self.k == 1.0 else max(1, int(round(n * self.k)))

    def finalize_pixel_art(self, dir_code_num, head_c, yaw_rad):
        mask = self.pbuf > 0
        nb = (
            np.roll(mask, 1, 0).astype(int) + np.roll(mask, -1, 0).astype(int)
            + np.roll(mask, 1, 1).astype(int) + np.roll(mask, -1, 1).astype(int)
        )
        spur = mask & (nb <= 1)
        self.pbuf[spur] = 0
        self.cbuf[spur] = 0
        self.zbuf[spur] = -1e9
        mask = self.pbuf > 0

        out = self.cbuf.copy()
        dil4 = (
            np.roll(mask, 1, 0) | np.roll(mask, -1, 0)
            | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
        )
        outer_ring = dil4 & (~mask)

        crease = np.zeros((self.h, self.w), dtype=bool)
        dz_thr = 2.6 * self.k
        torso_pids = (PID_CHEST, PID_WAIST, PID_RUMP, PID_NECK)
        head_pids = (PID_HEAD, PID_MUZZLE)

        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            p_nb = np.roll(np.roll(self.pbuf, dy, axis=0), dx, axis=1)
            z_nb = np.roll(np.roll(self.zbuf, dy, axis=0), dx, axis=1)
            diff_part = mask & (p_nb > 0) & (p_nb != self.pbuf)
            smooth_torso = np.isin(self.pbuf, torso_pids) & np.isin(p_nb, torso_pids)
            smooth_head = np.isin(self.pbuf, head_pids) & np.isin(p_nb, head_pids)
            ear_head = (
                (np.isin(self.pbuf, (PID_R_EAR, PID_L_EAR)) & (p_nb == PID_HEAD))
                | ((self.pbuf == PID_HEAD) & np.isin(p_nb, (PID_R_EAR, PID_L_EAR)))
            )
            head_chin = (~np.isin(self.pbuf, head_pids)) & np.isin(p_nb, head_pids) & (z_nb > self.zbuf + 1.2 * self.k)
            limb_sep = diff_part & (~smooth_torso) & (~smooth_head) & (~ear_head) & (z_nb > self.zbuf + dz_thr)
            ear_sep = ear_head & (z_nb > self.zbuf + 3.2 * self.k)
            crease |= (head_chin | limb_sep | ear_sep)

        # Symmetric inner leg separation on S (Front) and N (Back)
        if dir_code_num in (0, 4):
            for pr_id, pl_id in ((PID_RF_LEG, PID_LF_LEG), (PID_RR_LEG, PID_LR_LEG)):
                rm = (self.pbuf == pr_id)
                seams = np.zeros((self.h, self.w), dtype=bool)
                for dx_l in (-1, 1):
                    nb_r = np.roll(rm, dx_l, axis=1)
                    nb_cr = np.roll(crease, dx_l, axis=1)
                    seams |= (self.pbuf == pl_id) & nb_r & (~crease) & (~nb_cr)
                crease |= seams

        # Crisp 1px front-vs-rear leg separation on E/SE/NE when limbs pass close
        front_legs = (self.pbuf == PID_RF_LEG) | (self.pbuf == PID_LF_LEG)
        rear_legs  = (self.pbuf == PID_RR_LEG) | (self.pbuf == PID_LR_LEG)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            nb_rear = np.roll(np.roll(rear_legs, dy, axis=0), dx, axis=1)
            nb_cr = np.roll(np.roll(crease, dy, axis=0), dx, axis=1)
            crease |= front_legs & nb_rear & (~crease) & (~nb_cr)

        dark_union = outer_ring | crease
        c_nb = np.zeros((self.h, self.w), dtype=int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                c_nb += np.roll(np.roll(dark_union, dy, axis=0), dx, axis=1).astype(int)
        crease = crease & (c_nb >= 1)

        out[crease] = COL_OUTLINE
        out[outer_ring] = COL_OUTLINE

        # Head-anchored pixel eyes (front S, 3/4 SE, side E; strictly ZERO on back NE/N!)
        eye_map = EYE_MAPS.get(EYE_PRESET, EYE_MAP_DEFAULT)
        eye_rel = eye_map.get(dir_code_num)
        if eye_rel:
            hcx, hcy = self.head_px(head_c, yaw_rad)
            es = self.feature(2)
            for e in eye_rel:
                dx_e, dy_e = e[0], e[1]
                ew, eh = (self.feature(e[2]), self.feature(e[3])) if len(e) == 4 else (es, es)
                ix, iy = hcx + self.off(dx_e), hcy + self.off(dy_e)
                if 2 <= ix < self.w - 3 and 2 <= iy < self.h - 3:
                    region = self.pbuf[iy:iy + eh, ix:ix + ew]
                    if np.all((region == PID_HEAD) | (region == PID_MUZZLE)):
                        out[iy:iy + eh, ix:ix + ew] = COL_OUTLINE

        nose_map = {0: (0, 2), 1: (3, 1), 2: (7, 0)}
        if dir_code_num in nose_map:
            hcx, hcy = self.head_px(head_c, yaw_rad)
            nx, ny = hcx + self.off(nose_map[dir_code_num][0]), hcy + self.off(nose_map[dir_code_num][1])
            if 2 <= nx < self.w - 3 and 2 <= ny < self.h - 2:
                if self.pbuf[ny, nx] in (PID_MUZZLE, PID_HEAD):
                    out[ny, nx] = COL_OUTLINE
                    if dir_code_num == 0 and self.pbuf[ny, nx - 1] in (PID_MUZZLE, PID_HEAD):
                        out[ny, nx - 1] = COL_OUTLINE

        return Image.fromarray(out, "RGBA")


def build_front_leg(side_sign, sp, top_y, fwd, lift, wrist_fold, is_idle=False):
    top = (side_sign * sp["sh_x"], top_y, sp["sh_z"])
    foot_x = side_sign * (sp["sh_x"] * (0.88 if not is_idle else 0.96))
    ay = sp["ankle_y0"]
    paw_y = ay + lift
    paw_z = sp["sh_z"] + fwd
    if wrist_fold <= 0.05:
        mid_y = 0.52 * top_y + 0.48 * paw_y
        mid_z = 0.52 * sp["sh_z"] + 0.48 * paw_z - 0.12
        joint = (0.5 * (top[0] + foot_x), mid_y, mid_z)
        paw = (foot_x, paw_y, paw_z)
        toe = (foot_x, max(ay - 0.15, paw_y - 0.15), paw_z + 1.5)
        return top, joint, paw, toe
    tucked_z = paw_z - 1.15 * wrist_fold
    tucked_y = paw_y + 0.30 * wrist_fold
    joint, paw = solve_2bone_ik_yz(top, (foot_x, tucked_y, tucked_z), sp["L1_f"], sp["L2_f"], bend_dir=+1.0)
    toe = (paw[0], max(ay, paw[1] - 0.7 * wrist_fold), paw[2] + 1.2 * (1.0 - 0.5 * wrist_fold))
    return top, joint, paw, toe


def build_hind_leg(side_sign, sp, top_y, fwd, lift, is_idle=False):
    top = (side_sign * sp["hip_x"], top_y, sp["hip_z"])
    foot_x = side_sign * (sp["hip_x"] * (0.88 if not is_idle else 0.96))
    ay = sp["ankle_y0"]
    paw_raw = (foot_x, ay + lift, sp["hip_z"] + fwd)
    joint, paw = solve_2bone_ik_yz(top, paw_raw, sp["L1_r"], sp["L2_r"], bend_dir=-1.0)
    toe = (paw[0], max(ay - 0.15, paw[1] - (0.4 if lift > 0.5 else 0.15)), paw[2] + 1.55)
    return top, joint, paw, toe


PATAS_LONGE = 4.4       # de lado e em movimento, o mínimo entre a pata de cá e a de lá, para as quatro se lerem em todo quadro
PERNA_DE_LA = 3.6       # de lado e parado, quanto as pernas do lado de lá ficam à frente das de perto


def build_quad_frame(sp, kind, f_idx, dir_code_num, yaw_deg):
    yaw_rad = math.radians(yaw_deg)
    ang = 2.0 * math.pi * (f_idx / 8.0)
    if kind in ACTION_KEYS:     # nb3: atacar, levar dano e morrer, por cima do mesmo esqueleto
        return build_action_frame(sp, kind, f_idx, dir_code_num, yaw_rad)

    bob_front = bob_rear = head_bob = 0.0
    rf_fwd = lf_fwd = rr_fwd = lr_fwd = 0.0
    rf_lift = lf_lift = rr_lift = lr_lift = 0.0
    rf_fold = lf_fold = 0.0
    tail_bob_y = 0.0
    ear_perk = 0.0

    if kind == "idle":
        breath = 0.5 - 0.5 * math.cos(ang)
        bob_front = 0.55 * breath
        bob_rear  = 0.40 * breath
        head_bob  = 0.60 * breath
        tail_bob_y = 0.5 * math.cos(2.0 * ang)
        ear_perk = 0.35 * breath
        rf_fwd, lf_fwd = +0.6, -0.3
        rr_fwd, lr_fwd = -0.4, +0.4

    elif kind == "walk":
        fs = 0.60 if dir_code_num in (0, 4) else 1.0
        fl = 0.68 if dir_code_num in (0, 4) else 1.0
        stride_f = sp["stride_f"] * fs
        stride_r = sp["stride_r"] * fs
        lift_f = sp["lift_f"] * fl
        lift_r = sp["lift_r"] * fl

        # True 4-beat lateral walk: RR -> RF -> LR -> LF
        p_rr = (f_idx + 0) % 8
        p_rf = (f_idx + 6) % 8
        p_lr = (f_idx + 4) % 8
        p_lf = (f_idx + 2) % 8

        rr_fwd, rr_lift = stride_r * QUAD_WALK_FWD[p_rr], lift_r * QUAD_WALK_LIFT[p_rr]
        rf_fwd, rf_lift, rf_fold = stride_f * QUAD_WALK_FWD[p_rf], lift_f * QUAD_WALK_LIFT[p_rf], FRONT_WRIST_FOLD[p_rf]
        lr_fwd, lr_lift = stride_r * QUAD_WALK_FWD[p_lr], lift_r * QUAD_WALK_LIFT[p_lr]
        lf_fwd, lf_lift, lf_fold = stride_f * QUAD_WALK_FWD[p_lf], lift_f * QUAD_WALK_LIFT[p_lf], FRONT_WRIST_FOLD[p_lf]

        bob_front = 0.40 * math.sin(2.0 * ang)
        bob_rear  = 0.40 * math.sin(2.0 * ang - 0.6)
        head_bob  = 0.45 * math.sin(2.0 * ang + 0.2)
        tail_bob_y = 0.60 * math.sin(2.0 * ang - 0.8)
        ear_perk = 0.20 * math.sin(2.0 * ang - 0.3)

    elif kind == "run":
        fs = 0.58 if dir_code_num in (0, 4) else 1.0
        fl = 0.64 if dir_code_num in (0, 4) else 1.0
        stride_f = sp.get("run_stride", sp["stride_f"] * 1.15) * fs
        stride_r = sp.get("run_stride", sp["stride_r"] * 1.15) * fs
        lift_f = sp.get("run_lift", sp["lift_f"] * 1.6) * fl
        lift_r = sp.get("run_lift", sp["lift_r"] * 1.6) * fl

        p_rf = f_idx % 8
        p_lf = (f_idx + 2) % 8          # nb3: era 1; com 2 o par não corre colado e as quatro patas aparecem
        p_rr = f_idx % 8
        p_lr = (f_idx + 2) % 8

        rf_fwd, rf_lift, rf_fold = stride_f * QUAD_RUN_F_FWD[p_rf], lift_f * QUAD_RUN_F_LIFT[p_rf], QUAD_RUN_F_FOLD[p_rf]
        lf_fwd, lf_lift, lf_fold = stride_f * QUAD_RUN_F_FWD[p_lf], lift_f * QUAD_RUN_F_LIFT[p_lf], QUAD_RUN_F_FOLD[p_lf]
        rr_fwd, rr_lift = stride_r * QUAD_RUN_R_FWD[p_rr], lift_r * QUAD_RUN_R_LIFT[p_rr]
        lr_fwd, lr_lift = stride_r * QUAD_RUN_R_FWD[p_lr], lift_r * QUAD_RUN_R_LIFT[p_lr]

        bob_front = 1.35 * math.sin(ang - 0.6) + 0.45
        bob_rear  = 1.35 * math.sin(ang + 1.8) + 0.45
        head_bob  = 1.10 * math.sin(ang - 0.8) + 0.35
        tail_bob_y = 1.20 * math.sin(ang + 2.4)
        ear_perk = -0.55 * math.sin(ang - 0.5)

    return draw_quad(sp, ang, kind, dir_code_num, yaw_rad, bob_front, bob_rear, head_bob, tail_bob_y, ear_perk,
                     (rf_fwd, rf_lift, rf_fold), (lf_fwd, lf_lift, lf_fold), (rr_fwd, rr_lift), (lr_fwd, lr_lift))


def draw_quad(sp, ang, kind, dir_code_num, yaw_rad, bob_front, bob_rear, head_bob, tail_bob_y, ear_perk,
              rf, lf, rr, lr, head_dz=0.0, ear_back=0.0, tail_amp=1.0, wag_ang=None):
    """O desenho de um quadro (do original), com as pernas em (frente, altura[, dobra]) e, para a nb3, a cabeça
    avançando (head_dz), as orelhas deitando para trás (ear_back) e a cauda mais ou menos solta (tail_amp)."""
    rf_fwd, rf_lift, rf_fold = rf
    lf_fwd, lf_lift, lf_fold = lf
    rr_fwd, rr_lift = rr
    lr_fwd, lr_lift = lr
    sp = dict(sp, head_z=sp["head_z"] + head_dz)
    if wag_ang is None:
        wag_ang = ang
    chest_c = (0.0, sp["chest_y"] + bob_front, sp["chest_z"])
    waist_c = (0.0, sp["waist_y"] + 0.5 * (bob_front + bob_rear), sp["waist_z"])
    rump_c  = (0.0, sp["rump_y"]  + bob_rear, sp["rump_z"])

    head_c = (0.0, sp["head_y"] + head_bob, sp["head_z"])
    neck_a = (0.0, sp["chest_y"] + 1.2 + bob_front, sp["chest_z"] + 1.0)
    neck_b = (0.0, sp["head_y"] - 2.6 + head_bob, sp["head_z"] - 1.2)

    r_ear_a = (-sp["ear_x_base"], sp["head_y"] + sp["ear_y_base"] + head_bob, sp["head_z"] + sp["ear_z_base"])
    r_ear_b = (-sp["ear_x_tip"],  sp["head_y"] + sp["ear_y_tip"] + head_bob + ear_perk - 0.6 * ear_back,
               sp["head_z"] + sp["ear_z_tip"] - ear_back)
    l_ear_a = (+sp["ear_x_base"], sp["head_y"] + sp["ear_y_base"] + head_bob, sp["head_z"] + sp["ear_z_base"])
    l_ear_b = (+sp["ear_x_tip"],  sp["head_y"] + sp["ear_y_tip"] + head_bob + ear_perk - 0.6 * ear_back,
               sp["head_z"] + sp["ear_z_tip"] - ear_back)

    t_pts = []
    n_t = len(sp["tail_pts"])
    for idx, (bx, by, bz) in enumerate(sp["tail_pts"]):
        u = idx / float(max(1, n_t - 1))
        wag_x = tail_amp * sp["tail_wag_amp"] * (u ** 1.35) * math.sin(wag_ang - 0.55 * u)
        sway_y = tail_bob_y * u
        sway_z = 0.75 * u * math.cos(2.0 * ang - 0.5 * u)
        t_pts.append((bx + wag_x, sp["rump_y"] + by + bob_rear + sway_y, bz + sway_z))

    is_idle = (kind == "idle")
    rf_top, rf_j, rf_paw, rf_toe = build_front_leg(-1.0, sp, sp["sh_y"] + bob_front, rf_fwd, rf_lift, rf_fold, is_idle)
    lf_top, lf_j, lf_paw, lf_toe = build_front_leg(+1.0, sp, sp["sh_y"] + bob_front, lf_fwd, lf_lift, lf_fold, is_idle)
    rr_top, rr_j, rr_paw, rr_toe = build_hind_leg (-1.0, sp, sp["hip_y"] + bob_rear, rr_fwd, rr_lift, is_idle)
    lr_top, lr_j, lr_paw, lr_toe = build_hind_leg (+1.0, sp, sp["hip_y"] + bob_rear, lr_fwd, lr_lift, is_idle)
    if dir_code_num == 2:
        # nb3: de lado, as pernas de lá aparecem inteiras, com a pata só 2 blocos acima. Escondida atrás da de cá, a perna some e o site
        # desenha um bicho de duas patas; um pedaço solto, ou alto demais, volta desenhado como pata no ar
        curta = sp["L1_f"] < 4.5                      # perna curta (o porco): a barriga quase encosta no chão, então a de lá fica 1 bloco acima
        vao = PATAS_LONGE + (1.2 if curta else 0.0)

        def afasta(perto, longe):
            d = longe - perto
            return perto + (d if abs(d) >= vao else math.copysign(vao, d if abs(d) > 0.2 else 1.0))
        anda = PERNA_DE_LA if is_idle else 0.0
        fl, hl = (rf_fwd, rr_fwd) if is_idle else (afasta(rf_fwd, lf_fwd), afasta(rr_fwd, lr_fwd))
        qf, qh = (PERNA_DE_LA,) * 2 if is_idle else (math.copysign(1.4, fl - rf_fwd), math.copysign(1.4, hl - rr_fwd))
        lx = -2.6 if curta else -0.5
        la = dict(sp, sh_x=lx, hip_x=lx, sh_z=sp["sh_z"] + qf, hip_z=sp["hip_z"] + qh)
        lf_top, lf_j, lf_paw, lf_toe = build_front_leg(+1.0, la, sp["sh_y"] + bob_front, fl - (qf - anda), lf_lift, lf_fold, is_idle)
        lr_top, lr_j, lr_paw, lr_toe = build_hind_leg(+1.0, la, sp["hip_y"] + bob_rear, hl - (qh - anda), lr_lift, is_idle)

    cv = QuadPixelZCanvas(CELL, sp["foot_y"], PITCH_SIN)
    cv.draw_ellipsoid(chest_c, *sp["chest_r"], yaw_rad, PID_CHEST, COL_RIGHT)
    cv.draw_ellipsoid(waist_c, *sp["waist_r"], yaw_rad, PID_WAIST, COL_MID, z_bias=0.05)
    cv.draw_ellipsoid(rump_c,  *sp["rump_r"],  yaw_rad, PID_RUMP,  COL_RIGHT)
    cv.draw_capsule(neck_a, neck_b, 4.6, 4.2, yaw_rad, PID_NECK, COL_RIGHT, z_bias=0.06, steps=10)

    cv.draw_ellipsoid(head_c, *sp["head_r"], yaw_rad, PID_HEAD, COL_MID, z_bias=0.35)
    if sp["muzzle_len"] > 0.0:
        muzzle_c = (0.0, sp["head_y"] - 1.9 + head_bob, sp["head_z"] + sp["muzzle_len"])
        cv.draw_ellipsoid(muzzle_c, *sp["muzzle_r"], yaw_rad, PID_MUZZLE, COL_RIGHT, z_bias=0.38)
    cv.draw_capsule(r_ear_a, r_ear_b, sp["ear_ra"], sp["ear_rb"], yaw_rad, PID_R_EAR, COL_RIGHT, z_bias=0.25, steps=10)
    cv.draw_capsule(l_ear_a, l_ear_b, sp["ear_ra"], sp["ear_rb"], yaw_rad, PID_L_EAR, COL_LEFT,  z_bias=0.25, steps=10)

    for i in range(n_t - 1):
        cv.draw_capsule(t_pts[i], t_pts[i + 1], sp["tail_r"][i], sp["tail_r"][i + 1], yaw_rad, PID_TAIL, COL_MID, z_bias=0.10 + 0.02 * i, steps=10)

    for (top, jnt, paw, toe, pid, col) in (
        (rf_top, rf_j, rf_paw, rf_toe, PID_RF_LEG, COL_RIGHT),
        (lf_top, lf_j, lf_paw, lf_toe, PID_LF_LEG, COL_LEFT),
        (rr_top, rr_j, rr_paw, rr_toe, PID_RR_LEG, COL_RIGHT),
        (lr_top, lr_j, lr_paw, lr_toe, PID_LR_LEG, COL_LEFT),
    ):
        is_rear = pid in (PID_RR_LEG, PID_LR_LEG)
        ra = sp["leg_ra_r"] if is_rear else sp["leg_ra_f"]
        rb = sp["leg_rb_r"] if is_rear else sp["leg_rb_f"]
        cv.draw_capsule(top, jnt, ra, rb, yaw_rad, pid, col, z_bias=0.14, steps=10)
        cv.draw_capsule(jnt, paw, rb, 1.9, yaw_rad, pid, col, z_bias=0.16, steps=10)
        cv.draw_capsule(paw, toe, 2.05, 1.85, yaw_rad, pid, col, z_bias=0.18, steps=6)

    return cv.finalize_pixel_art(dir_code_num, head_c, yaw_rad)


# ---------------------------------------------------------------------------------------------- nb3: ações e saída
ACTION_KEYS = ("attack", "hurt", "death")
IDLE_STANCE = (+0.6, -0.3, -0.4, +0.4)      # rf, lf, rr, lr parados (o mesmo do parado do original)

# Curvas de 8 quadros (o quadro 0 é a pose parada). dz: o corpo para a frente (+) ou para trás (-); dy: o corpo
# desce (-); hz/hy: a cabeça além do corpo; ear: orelhas para trás; step: as patas da frente avançam.
ATTACK = {"dz": [0.0, -1.2, -1.8, 1.0, 2.6, 2.6, 1.4, 0.4], "dy": [0.0, -0.8, -1.2, -0.4, -0.2, -0.2, -0.1, 0.0],
          "hz": [0.0, -0.8, -1.2, 1.5, 2.8, 2.6, 1.2, 0.3], "hy": [0.0, 0.5, 0.8, -0.6, -1.2, -1.0, -0.4, 0.0],
          "ear": [0.0, 0.8, 1.2, 0.4, 0.0, 0.0, 0.2, 0.0], "step": [0.0, 0.0, 0.0, 1.4, 2.6, 2.6, 1.4, 0.4],
          "lift": [0.0, 0.0, 0.0, 1.2, 0.3, 0.0, 0.0, 0.0], "tail": 0.35}
HURT = {"dz": [0.0, -1.6, -2.2, -1.8, -1.2, -0.7, -0.3, 0.0], "dy": [0.0, -0.6, -0.9, -0.7, -0.4, -0.2, -0.1, 0.0],
        "hz": [0.0, -1.2, -1.6, -1.2, -0.8, -0.4, -0.2, 0.0], "hy": [0.0, 1.0, 1.2, 0.8, 0.4, 0.2, 0.0, 0.0],
        "ear": [0.0, 1.6, 1.8, 1.4, 1.0, 0.6, 0.2, 0.0], "step": [0.0] * 8,
        "lift": [0.0, 0.8, 0.4, 0.0, 0.0, 0.0, 0.0, 0.0], "tail": 0.15}
DEATH_FRAC = [0.0, 0.05, 0.15, 0.35, 0.6, 0.85, 0.97, 1.0]


def _shift(sp, dz, dy):
    """O corpo, a cabeça e a cauda inteiros andando dz para a frente e dy para cima (as patas ficam no chão)."""
    sp = copy.deepcopy(sp)
    for k in ("chest_z", "waist_z", "rump_z", "head_z", "sh_z", "hip_z"):
        sp[k] += dz
    for k in ("chest_y", "waist_y", "rump_y", "head_y", "sh_y", "hip_y"):
        sp[k] += dy
    for pt in sp["tail_pts"]:
        pt[2] += dz
    return sp


def build_action_frame(sp, kind, k, dnum, yaw_rad):
    ang = 2.0 * math.pi * (k / 8.0)
    rf0, lf0, rr0, lr0 = IDLE_STANCE
    if kind == "death":
        f = DEATH_FRAC[k]
        low = sp["chest_y"] - sp["chest_r"][1] - 0.8          # deitado: a barriga quase no chão
        s2 = _shift(sp, -0.6 * f, -low * f)
        fold = max(0.1, min(1.0, 1.6 * f))
        return draw_quad(s2, ang, kind, dnum, yaw_rad, 0.0, 0.0, -2.0 * f, -0.4 * f, -0.6 * f,
                         (rf0 + 0.6 * f + 2.6 * f, 0.0, fold), (lf0 + 0.6 * f + 2.2 * f, 0.0, fold),
                         (rr0 + 0.6 * f - 2.6 * f, 0.0), (lr0 + 0.6 * f - 2.2 * f, 0.0),
                         head_dz=1.2 * f, ear_back=1.6 * f, tail_amp=max(0.0, 0.3 * (1 - f)), wag_ang=0.0)
    c = ATTACK if kind == "attack" else HURT
    dz, dy = c["dz"][k], c["dy"][k]
    s2 = _shift(sp, dz, dy)
    step, lift = c["step"][k], c["lift"][k]
    # as patas de trás ficam onde estavam (frente relativa ao corpo = - dz); as da frente avançam step
    return draw_quad(s2, ang, kind, dnum, yaw_rad, 0.0, 0.0, c["hy"][k], 0.0, -0.3 * c["ear"][k],
                     (rf0 - dz + step, lift, 0.6 if lift > 0.2 else 0.0),
                     (lf0 - dz + 0.8 * step, 0.5 * lift, 0.4 if lift > 0.2 else 0.0),
                     (rr0 - dz, 0.0), (lr0 - dz, 0.0),
                     head_dz=c["hz"][k], ear_back=c["ear"][k], tail_amp=c["tail"], wag_ang=ang)


TIPOS = {"cao": "dog_shiba", "gato": "cat_chibi", "porco": "teacup_piggy", "raposa": "fox_spirit"}
NB3_DIRS = {"S": (0, 0.0), "SE": (1, 45.0), "E": (2, 90.0), "N": (4, 180.0)}
NB3_CYCLES = {"idle": "idle", "move": "walk", "run": "run", "attack": "attack", "hurt": "hurt", "death": "death"}


# nb3: olhos por boneco, (dx, dy) um olho 2x2 ou (dx, dy, w, h). Na diagonal do fantasma grande (bonecos3d) o
# segundo olho do mapa original caía fora da cabeça; ali ele fica à direita do primeiro. Tem 1 pixel de largura porque
# na carta (caixa 40x64, escala 1,07) essa coluna sai dobrada e o olho fica igual ao da esquerda, 2x2 (a diagonal só
# aparece na folha de 4 poses).
EYE_MAP_DEFAULT = {0: [(-4, 0), (3, 0)], 1: [(-1, 0), (5, -1)], 2: [(4, -1)]}
EYE_MAPS = {"fantasma_grande": {0: [(-4, 0), (3, 0)], 1: [(-1, 0), (3, 0, 1, 2)], 2: [(4, -1)]}}
EYE_PRESET = None


def build_set(sp):
    """Todos os quadros no formato dos conjuntos da nb3: pose_<dir> e <ciclo>_<dir>_<k> (S, E, N; 8 quadros)."""
    out = {}
    for d in ("SE", "S", "N", "E"):
        dnum, yaw = NB3_DIRS[d]
        out[f"pose_{d}"] = build_quad_frame(sp, "idle", 0, dnum, yaw)
    for cyc, kind in NB3_CYCLES.items():
        for d in ("S", "E", "N"):
            dnum, yaw = NB3_DIRS[d]
            for k in range(8):
                out[f"{cyc}_{d}_{k}"] = build_quad_frame(sp, kind, k, dnum, yaw)
    return out


def save_set(frames, out_dir, body="quadrupede", preset="dog_shiba", extra=None):
    os.makedirs(out_dir, exist_ok=True)
    keys = list(frames)
    atlas = Image.new("RGB", (CELL, CELL * len(keys)), (255, 0, 255))
    meta = {}
    for i, key in enumerate(keys):
        atlas.paste(frames[key], (0, i * CELL), frames[key])
        meta[key] = [0, i * CELL, CELL, CELL]
    atlas.save(os.path.join(out_dir, f"{body}.png"), optimize=True)
    json.dump({"body": body, "box": [CELL, CELL], "paleta": "humano", "quadros": 8, "frames": meta,
               "source": f"feitos por código (tools/quad3d.py, tipo {preset}; adaptado do nb3-pixel-character-craft, MIT)",
               **(extra or {})},
              open(os.path.join(out_dir, f"{body}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"{len(keys)} quadros de {body} em {out_dir}")


def save_gif(frames, path, scale=4):
    """Prévia: as 5 animações lado a lado, de frente, de lado e de costas, sobre fundo escuro."""
    rows = []
    for d in ("S", "E", "N"):
        rows.append([[frames[f"{c}_{d}_{k}"] for c in NB3_CYCLES] for k in range(8)])
    pad = 4
    W = len(NB3_CYCLES) * (CELL + pad) + pad
    H = 3 * (CELL + pad) + pad
    shots = []
    for k in range(8):
        im = Image.new("RGBA", (W, H), (40, 38, 46, 255))
        for r, d in enumerate(("S", "E", "N")):
            for ci, c in enumerate(NB3_CYCLES):
                im.alpha_composite(frames[f"{c}_{d}_{k}"], (pad + ci * (CELL + pad), pad + r * (CELL + pad)))
        shots.append(im.convert("RGB").resize((W * scale, H * scale), Image.NEAREST))
    shots[0].save(path, save_all=True, append_images=shots[1:], duration=130, loop=0)
    print(f"prévia: {path}")


def main():
    p = argparse.ArgumentParser(description="Bonecos de quadrúpede por código para a nb3-non-humanoid")
    p.add_argument("--preset", choices=list(SPECIES_PRESETS), default="dog_shiba")
    p.add_argument("--tipo", choices=list(TIPOS), help="um dos tipos da nb3 (grava quadrupede_<tipo>; cao = quadrupede)")
    p.add_argument("--todos", action="store_true", help="grava os 4 tipos (cão, gato, porco, raposa)")
    p.add_argument("--head-scale", type=float, default=1.0)
    p.add_argument("--body-length", type=float, default=1.0)
    p.add_argument("--body-chub", type=float, default=1.0)
    p.add_argument("--leg-length", type=float, default=1.0)
    p.add_argument("--muzzle-scale", type=float, default=1.0)
    p.add_argument("--ear-scale", type=float, default=1.0)
    p.add_argument("--tail-scale", type=float, default=1.0)
    p.add_argument("--out", help="pasta onde gravar quadrupede.png e quadrupede.json (cards/bonecos na skill)")
    p.add_argument("--gif", help="grava uma prévia animada")
    a = p.parse_args()
    if not a.out and not a.gif:
        p.error("diga --out e/ou --gif")
    jobs = list(TIPOS) if a.todos else [a.tipo] if a.tipo else [None]
    for tipo in jobs:
        preset = TIPOS[tipo] if tipo else a.preset
        sp = apply_anatomy_sliders(SPECIES_PRESETS[preset], a.head_scale, a.body_length, a.body_chub, a.leg_length,
                                   a.muzzle_scale, a.ear_scale, a.tail_scale)
        global EYE_PRESET
        EYE_PRESET = preset
        frames = build_set(sp)
        name = "quadrupede" if tipo in (None, "cao") else f"quadrupede_{tipo}"
        if a.out:
            save_set(frames, a.out, body=name, preset=preset)
        if a.gif:
            save_gif(frames, a.gif if len(jobs) == 1 else a.gif.replace(".gif", f"_{tipo}.gif"))


if __name__ == "__main__":
    main()
