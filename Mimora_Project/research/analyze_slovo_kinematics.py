import json
import math
import pathlib
import collections

RAW = pathlib.Path('research/raw')
data = json.loads((RAW / 'slovo_landmarks_1000.json').read_text(encoding='utf-8'))
print(f"Loaded {len(data)} Slovo classes from slovo_landmarks_1000.json")

# MediaPipe 21 hand landmarks:
# 0: WRIST
# 1..4: THUMB (CMC, MCP, IP, TIP)
# 5..8: INDEX (MCP, PIP, DIP, TIP)
# 9..12: MIDDLE (MCP, PIP, DIP, TIP)
# 13..16: RING (MCP, PIP, DIP, TIP)
# 17..20: PINKY (MCP, PIP, DIP, TIP)

def v_sub(a, b):
    return (a['x'] - b['x'], a['y'] - b['y'], a['z'] - b['z'])

def v_len(v):
    return math.sqrt(v[0]*v[0] + v[1]*v[1] + v[2]*v[2]) or 1e-6

def v_norm(v):
    l = v_len(v)
    return (v[0]/l, v[1]/l, v[2]/l)

def v_dot(a, b):
    return a[0]*b[0] + a[1]*b[1] + a[2]*b[2]

def v_cross(a, b):
    return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])

def angle_deg(v1, v2):
    d = max(-1.0, min(1.0, v_dot(v_norm(v1), v_norm(v2))))
    return math.degrees(math.acos(d))

def analyze_hand_pose(pts):
    """Given 21 MediaPipe 3D points, compute per-finger flexion, thumb state, spread, extfidir, palmor."""
    w = pts[0]
    palm_scale = v_len(v_sub(pts[9], w))  # wrist to middle MCP

    # For each finger (index=5..8, middle=9..12, ring=13..16, pinky=17..20):
    # Compute MCP bend angle (wrist->MCP vs MCP->PIP) and PIP/DIP curl angle (MCP->PIP vs PIP->TIP)
    fingers = {}
    for name, mcp_i in [('index', 5), ('middle', 9), ('ring', 13), ('pinky', 17)]:
        mcp, pip, dip, tip = pts[mcp_i], pts[mcp_i+1], pts[mcp_i+2], pts[mcp_i+3]
        v_palm = v_sub(mcp, w)
        v_prox = v_sub(pip, mcp)
        v_dist = v_sub(tip, pip)
        mcp_ang = angle_deg(v_palm, v_prox)   # 0 = straight with palm, 70+ = bent at MCP
        pip_ang = angle_deg(v_prox, v_dist)   # 0 = straight phalanges, 60+ = hooked/curled
        tip_dist = v_len(v_sub(tip, w)) / palm_scale
        # Classify finger state: 'straight', 'flat_bent' (MCP bent, PIP straight), 'curved', 'hooked', 'closed'
        if tip_dist < 1.15 or (mcp_ang > 55 and pip_ang > 65):
            state = 'closed'
        elif pip_ang > 55 and mcp_ang <= 45:
            state = 'hooked'
        elif mcp_ang > 50 and pip_ang <= 40:
            state = 'flat_bent'
        elif mcp_ang > 32 or pip_ang > 35:
            state = 'curved'
        else:
            state = 'straight'
        fingers[name] = {
            'state': state,
            'mcp_ang': round(mcp_ang, 1),
            'pip_ang': round(pip_ang, 1),
            'tip_dist': round(tip_dist, 2)
        }

    # Thumb state (1..4):
    t_cmc, t_mcp, t_ip, t_tip = pts[1], pts[2], pts[3], pts[4]
    t_ang = angle_deg(v_sub(t_mcp, t_cmc), v_sub(t_tip, t_mcp))
    # Distance from thumb tip to index tip (8), middle tip (12), pinky MCP (17)
    d_t_idx = v_len(v_sub(t_tip, pts[8])) / palm_scale
    d_t_mid = v_len(v_sub(t_tip, pts[12])) / palm_scale
    d_t_pinky_base = v_len(v_sub(t_tip, pts[17])) / palm_scale
    d_t_index_base = v_len(v_sub(t_tip, pts[5])) / palm_scale

    if d_t_idx < 0.42:
        thumb_state = 'pinch_index'
    elif d_t_mid < 0.45:
        thumb_state = 'pinch_all'
    elif d_t_pinky_base < 0.85:
        thumb_state = 'across'
    elif d_t_index_base > 0.78:
        thumb_state = 'out'
    else:
        thumb_state = 'open'

    # Spread between index (8) and middle (12)
    spread_23 = v_len(v_sub(pts[8], pts[12])) / palm_scale

    # Extended finger direction vector (wrist 0 -> middle MCP 9 or index TIP 8)
    # Note: MediaPipe x is right (in image, so left in signer space), y is down (+y is down), z is depth
    v_dir = v_norm(v_sub(pts[9], w))
    # Convert from image coords (x_img: right, y_img: down, z_img: toward camera)
    # to signer HamNoSys coords (x: right=-x_img, y: up=-y_img, z: out=-z_img)
    sx, sy, sz = -v_dir[0], -v_dir[1], -v_dir[2]

    # Palm normal from cross(index_MCP - wrist, pinky_MCP - wrist)
    v_idx = v_sub(pts[5], w)
    v_pnk = v_sub(pts[17], w)
    p_norm = v_norm(v_cross(v_idx, v_pnk))
    px, py, pz = -p_norm[0], -p_norm[1], -p_norm[2]

    return {
        'fingers': fingers,
        'thumb': thumb_state,
        'spread_23': round(spread_23, 2),
        'ext_vec': (round(sx, 2), round(sy, 2), round(sz, 2)),
        'palm_vec': (round(px, 2), round(py, 2), round(pz, 2)),
        'wrist_xy': (round(w['x'], 3), round(w['y'], 3), round(w['z'], 3)),
    }

# Test on 15 well-known Slovo words
for w in ['привет', 'спасибо', 'пожалуйста', 'да', 'нет', 'дом', 'школа', 'вода', 'работать', 'любовь', 'мама', 'папа', 'друг', 'время', 'деньги']:
    if w in data:
        kf = data[w]['keyframes']
        mid_fr = kf[len(kf)//2]
        h1 = mid_fr.get('hand 1') or mid_fr.get('hand 2')
        if h1:
            pose = analyze_hand_pose(h1)
            f_str = ", ".join(f"{k}:{v['state']}" for k, v in pose['fingers'].items())
            print(f"{w:12s} | 2H={data[w]['two_hand_ratio']:.2f} | thumb={pose['thumb']:11s} | {f_str} | wrist={pose['wrist_xy']}")
