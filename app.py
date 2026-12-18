import asyncio
import base64
import hashlib
import hmac
import json
import random
import re
import time
import uuid as uuid_mod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import aiohttp
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from flask import Flask, jsonify, request


app = Flask(__name__)

BRAND_NAME = "RAFIN-TxT"

REGION_LANG: Dict[str, str] = {
    "ME": "ar", "IND": "hi", "ID": "id", "VN": "vi", "TH": "th",
    "BD": "bn", "PK": "ur", "TW": "zh", "CIS": "ru", "SAC": "es", "BR": "pt",
}

RELEASE_VER = "OB55"
GAME_VERSION = "1.132.21"
CLIENT_VERSION = "1.132.21"
CLIENT_VERSION_CODE = "2019121229"

HEX_KEY_STR = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
HEX_KEY = HEX_KEY_STR.encode("utf-8")
AES_KEY = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AES_IV = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

KEYSTREAM = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30,
    0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31,
    0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

FIELD_22 = bytes.fromhex(
    "47475245010101006d020000b260ee08e1f86b4c57f9c70f86bba26ed5d1436bcf52e142db3249d905eded757764991ca31a8373cdd26eab"
    "91b80f3f1f6f262f4f10b895d7b6937ddba30a27197453890e9da49373f736c679b8254e2f8e1623e91084a5fdd5374fe478ff99e010834553fddeb"
    "0bec4018d142e49df9bb236675b67e852f92a43586f7a7d4d0d7a197a1d4da32714dab4d069ad53214e2c33b3877420a12459738c4c619cbd815fa8"
    "78bbd104776bb3e1ac7818d5397b04a666ac57f682763ff2df31bc2f846ddc7904f3dce1bda0c4b01f9698e9166f98c84f92640abe3f6317834a42e"
    "5c12573b46842c1a6ea8fe6ca9c006dca48a2087e1f983dfb5692771e4a0b15b337ad669b1d08b40862b176bace5331b49a767375b1a8469012aa70"
    "a67b55fe71b72478201d0b3ac7269c064c960361e92ee7ba8a42cc6b582bf9b965fb388fa9172ad44c4b073ac23c02080a6bcd106b691ffdf4c7cf7"
    "1e42f2063fcf196e9bddc5e85be1fe5048eb1b31b460efbb46d76195eef9904c4cba326f2e17ff51fec17dd965aa06dadd4ab07d6966e4a7c38e8af"
    "d66dfde56c872bb87516a8f7313c797e4d80e5ad4a5f7afad95c1e0449254adae052e71a3fb98399f93ab30848e0d23252dd45e6fd41bc5fa7303df"
    "b846a8fd713a0032a0b0ae96dfba1bbe41d20abd8099e2cb7fccc329d25bd153029139ef05d090a5093ea557693c0a8d491395b8a23ca844b3887dd"
    "5dfc29ac06f4b9be87883a793211b973465e2644c4f5de02b8ab01571401203fc2740423826858cc6da0194c195d27aac4ec4b9d23d506c1501d064"
    "40aca3fc180926d75d4a004d3dff21eb4ea1e8c86e6c9627248eff953e1d192d5c8efc006a7e512388ef2ebdb72ee3ad42d719f28e8f994e12ebf4c"
    "79f2ffe3abd7408ccd2236a7b89b2606247a732c10c4"
)

LOGIN_HOST = "loginbp.ppmainecoonghj.com"
CLIENTBP_MAIN = "https://clientbp.ppmainecoonghj.com"
CLIENTBP_IND = "https://clientbp.freefireind.in"

SKILL_HOMOR = 5506
MINI_CLAIM_AVATAR = bytes.fromhex("27D278C557914A29991290FC2DC8F6D2")
MINI_CHOOSE_PIC = bytes.fromhex("9BB7A317CD235254FED71EC2EBA1E718")

DEVICE_SPECS = [
    ("samsung SM-A155F", "samsung", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "390", 5600, True),
    ("samsung SM-A525F", "samsung", "ARM64 FP ASIMD AES | 2300 | 8", "Adreno (TM) 618", 1610, 720, "405", 6144, True),
    ("samsung SM-E135F", "samsung", "ARM64 FP ASIMD AES | 2002 | 8", "Mali-G52", 1610, 720, "338", 4096, True),
    ("samsung SM-M135F", "samsung", "ARM64 FP ASIMD AES | 2000 | 8", "Mali-G52 MP1", 1610, 720, "400", 4096, True),
    ("samsung SM-G998B", "samsung", "ARM64 FP ASIMD AES | 2840 | 8", "Adreno (TM) 660", 1610, 720, "420", 8192, True),
    ("Redmi Note 10", "Xiaomi", "ARM64 FP ASIMD AES | 2200 | 8", "Adreno (TM) 612", 1610, 720, "409", 4096, True),
    ("Redmi Note 11", "Xiaomi", "ARM64 FP ASIMD AES | 2400 | 8", "Adreno (TM) 610", 1610, 720, "409", 6144, True),
    ("Redmi Note 12", "Xiaomi", "ARM64 FP ASIMD AES | 2800 | 8", "Adreno (TM) 610", 1610, 720, "395", 6144, True),
    ("Poco X3", "POCO", "ARM64 FP ASIMD AES | 2300 | 8", "Adreno (TM) 618", 1610, 720, "395", 6144, True),
    ("realme RMX3630", "realme", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "400", 6144, True),
    ("realme RMX3363", "realme", "ARM64 FP ASIMD AES | 2400 | 8", "Adreno (TM) 642", 1610, 720, "409", 8192, True),
    ("vivo V2149", "vivo", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "400", 6144, True),
    ("OPPO CPH2211", "OPPO", "ARM64 FP ASIMD AES | 2200 | 8", "Adreno (TM) 619", 1610, 720, "409", 8192, True),
    ("HONOR LGN-LX2", "HONOR", "ARM64 FP ASIMD AES | 2400 | 8", "Adreno (TM) 610", 1610, 720, "272", 6144, True),
    ("OnePlus CPH2411", "OnePlus", "ARM64 FP ASIMD AES | 2800 | 8", "Adreno (TM) 619", 1610, 720, "401", 8192, True),
    ("Infinix X6819", "Infinix", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "396", 8192, True),
    ("TECNO KI5", "TECNO", "ARM64 FP ASIMD AES | 2000 | 8", "Mali-G52 MC2", 1610, 720, "269", 4096, True),
]

ANDROID_VERSIONS = [
    ("Android OS 11 / API-30 (RP1A.201005.001)", "11", "30"),
    ("Android OS 12 / API-31 (SP1A.210812.016)", "12", "31"),
    ("Android OS 12L / API-32 (SP2A.220505.002)", "12", "32"),
    ("Android OS 13 / API-33 (TQ3A.230805.001)", "13", "33"),
    ("Android OS 14 / API-34 (UP1A.231005.007)", "14", "34"),
]

NETWORKS = ["WIFI", "4G", "4G", "5G"]

REGION_CARRIERS: Dict[str, List[str]] = {
    "BD": ["Grameenphone", "Robi", "Banglalink", "airtel", "Teletalk"],
    "IND": ["airtel", "Jio 4G", "Vi India", "BSNL"],
    "ID": ["Telkomsel", "Indosat", "XL Axiata", "Tri"],
    "PK": ["Jazz", "Zong", "Telenor", "Ufone"],
    "ME": ["STC", "Mobily", "Etisalat", "du"],
    "BR": ["Vivo", "Claro", "TIM", "Oi"],
    "TH": ["AIS", "TrueMove H", "dtac"],
    "VN": ["Viettel", "Mobifone", "Vinaphone"],
    "TW": ["Chunghwa", "Taiwan Mobile", "FarEasTone"],
    "CIS": ["MTS", "Beeline", "MegaFon"],
    "SAC": ["Claro", "Movistar", "Entel"],
}

REGION_CITIES: Dict[str, List[Tuple[str, str]]] = {
    "BD": [("Dhaka", "C"), ("Chattogram", "B"), ("Khulna", "D"), ("Sylhet", "G"), ("Rajshahi", "E")],
    "IND": [("Coimbatore", "TN"), ("Mumbai", "MH"), ("Delhi", "DL"), ("Bengaluru", "KA")],
    "ID": [("Jakarta", "JK"), ("Bandung", "JB"), ("Surabaya", "JI")],
    "PK": [("Lahore", "PB"), ("Karachi", "SD"), ("Islamabad", "IS")],
    "BR": [("Sao Paulo", "SP"), ("Rio de Janeiro", "RJ")],
}

SDK_VERS = ["4.0.39", "4.0.40", "4.0.41", "4.0.42", "4.0.44"]

_VER_CACHE: Dict[str, Tuple[Dict[str, str], float]] = {}


def _deterministic_uuid(seed: str) -> str:
    h = hashlib.sha256(seed.encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-4{h[13:16]}-a{h[17:20]}-{h[20:32]}"


def _deterministic_ip(seed: str, region: str = "BD") -> str:
    h = hashlib.sha256(f"ip:{region}:{seed}".encode()).digest()
    reg = region.upper()
    if reg in ("IND", "IN"):
        pairs = [(27, 56), (49, 36), (106, 200), (157, 48), (223, 178)]
        a, b = pairs[h[0] % len(pairs)]
        return f"{a}.{b}.{1 + (h[1] % 253)}.{2 + (h[2] % 251)}"
    bd_pairs = [(103, 108), (103, 230), (27, 147), (118, 179), (103, 145)]
    a, b = bd_pairs[h[0] % len(bd_pairs)]
    return f"{a}.{b}.{1 + (h[1] % 253)}.{2 + (h[2] % 251)}"


def _pick_seeded(arr: list, hash_buf: bytes, offset: int):
    idx = int.from_bytes(hash_buf[offset % (len(hash_buf) - 1): offset % (len(hash_buf) - 1) + 2], "big")
    return arr[idx % len(arr)]


def build_device_and_ip(uid: str, region: str = "BD") -> Tuple[Dict[str, Any], str]:
    reg = (region or "BD").upper()
    is_ind = reg in ("IND", "IN")
    seed = str(uid or uuid_mod.uuid4()).strip()
    h = hashlib.sha256(f"dev-profile:{reg}:{seed}".encode()).digest()
    dev_uuid = _deterministic_uuid(f"dev:{seed}")
    device_id = f"02-{dev_uuid}"
    spec = _pick_seeded(DEVICE_SPECS, h, 0)
    android_full, android_ver, _ = _pick_seeded(ANDROID_VERSIONS, h, 2)
    operator = _pick_seeded(REGION_CARRIERS.get(reg, REGION_CARRIERS["BD"]), h, 6)
    cities = REGION_CITIES.get(reg, REGION_CITIES["IND"] if is_ind else REGION_CITIES["BD"])
    city, state_code = _pick_seeded(cities, h, 8)
    network = _pick_seeded(NETWORKS, h, 10)
    sdk = _pick_seeded(SDK_VERS, h, 12)
    gpu_full = (
        "OpenGL ES 3.2 v1.r38p1" if "Mali" in spec[3]
        else "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)"
    )
    apk_sig = "dd9d4c174e0472d34b7fd34bd5924bc9" if is_ind else "b8e0cd5e295eee42f5860d3c86e483dd"
    if is_ind:
        lib_path = "/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/lib/arm64"
        apk_path = f"{apk_sig}|/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/base.apk"
    else:
        lib_path = "/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/lib/arm64"
        apk_path = f"{apk_sig}|/data/app/~~vedwAbbHwtiShSYZg7WYSg==/com.dts.freefireth-wUl0d9zHDdl9ByuesHW2xQ==/base.apk"
    dev = {
        "model": spec[0], "cpu": spec[2], "gpu": spec[3], "gpu_full": gpu_full,
        "w": spec[4], "h": spec[5], "dpi": spec[6], "ram": spec[7],
        "arm_bits": "64" if spec[8] else "32", "android_full": android_full,
        "android_ver": android_ver, "operator": operator, "network": network,
        "sdk": sdk, "device_id": device_id, "uuid": _deterministic_uuid(f"ad:{seed}"),
        "lib_path": lib_path, "apk_path": apk_path, "city": city, "state_code": state_code,
    }
    return dev, _deterministic_ip(seed, reg)


async def get_version_config(session: aiohttp.ClientSession, region: str = "BD") -> Dict[str, str]:
    reg = (region or "BD").upper()
    cached = _VER_CACHE.get(reg)
    if cached and time.time() - cached[1] < 7200:
        return cached[0]
    is_ind = reg in ("IND", "IN")
    def_ver = "1.134.14" if is_ind else CLIENT_VERSION
    def_code = "2019121269" if is_ind else CLIENT_VERSION_CODE
    def_sign = "1.6168622e0868ddbd" if is_ind else "1.7808b26c4b1c200c"
    lang = REGION_LANG.get(reg, "en")
    url = (
        f"https://version.ggwhitehawk.com/live/ver.php?version={def_ver}"
        f"&lang={lang}&device=android&channel=android&appstore=googleplay"
        f"&region={'IND' if is_ind else reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
    )
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as resp:
            if resp.status == 200:
                d = await resp.json(content_type=None)
                if d and d.get("server_url"):
                    cfg = {
                        "release_version": RELEASE_VER,
                        "client_version": def_ver,
                        "client_version_code": def_code,
                        "server_url": str(d["server_url"]).rstrip("/"),
                        "vercfg_sign": def_sign,
                    }
                    _VER_CACHE[reg] = (cfg, time.time())
                    return cfg
    except Exception:
        pass
    cfg = {
        "release_version": RELEASE_VER,
        "client_version": def_ver,
        "client_version_code": def_code,
        "server_url": f"https://{LOGIN_HOST}",
        "vercfg_sign": def_sign,
    }
    _VER_CACHE[reg] = (cfg, time.time())
    return cfg


def is_ban_indicator(raw: Any) -> bool:
    s = raw.decode("latin1", errors="ignore") if isinstance(raw, (bytes, bytearray)) else str(raw or "")
    s = s.lower()
    return any(k in s for k in (
        "protection bypass", "account banned", "suspended",
        "frozen", "cheat", "permanently banned",
    ))


def aes_encrypt(data: bytes) -> bytes:
    cipher = Cipher(algorithms.AES(AES_KEY), modes.CBC(AES_IV), backend=default_backend())
    enc = cipher.encryptor()
    pad = 16 - (len(data) % 16)
    return enc.update(data + bytes([pad] * pad)) + enc.finalize()


def encode_varint(n: int) -> bytes:
    n = int(n) & 0xFFFFFFFFFFFFFFFF
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def create_proto_field(field_num: int, value: Any) -> bytes:
    if value is None:
        return b""
    if isinstance(value, bool):
        return encode_varint((field_num << 3) | 0) + encode_varint(1 if value else 0)
    if isinstance(value, int):
        return encode_varint((field_num << 3) | 0) + encode_varint(value)
    if isinstance(value, (str, bytes)):
        ev = value.encode("utf-8") if isinstance(value, str) else value
        return encode_varint((field_num << 3) | 2) + encode_varint(len(ev)) + ev
    if isinstance(value, (list, tuple)):
        return b"".join(create_proto_field(field_num, x) for x in value)
    if isinstance(value, dict):
        nested = build_proto(value)
        return encode_varint((field_num << 3) | 2) + encode_varint(len(nested)) + nested
    return b""


def build_proto(fields: Dict[int, Any]) -> bytes:
    return b"".join(create_proto_field(k, fields[k]) for k in sorted(int(x) for x in fields))


def encode_f14(s: str) -> bytes:
    raw = s.encode("latin1", errors="ignore")
    return bytes((raw[i] ^ KEYSTREAM[i % len(KEYSTREAM)]) & 0xFF for i in range(len(raw)))


def _read_varint(buf: bytes, pos: int) -> Tuple[Optional[int], int]:
    val = 0
    shift = 0
    n = len(buf)
    while pos < n:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7
        if shift > 63:
            return None, pos
    return None, pos


def decode_proto_raw_bytes(buf: bytes) -> Tuple[Dict[int, bytes], int]:
    out: Dict[int, bytes] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        key, pos = _read_varint(buf, pos)
        if key is None or key == 0:
            return {}, 0
        fn = key >> 3
        wt = key & 7
        if fn == 0:
            return {}, 0
        if wt == 0:
            _, pos = _read_varint(buf, pos)
        elif wt == 1:
            if pos + 8 > n:
                return {}, 0
            pos += 8
        elif wt == 2:
            ln, pos = _read_varint(buf, pos)
            if ln is None or ln < 0 or pos + ln > n:
                return {}, 0
            out[fn] = buf[pos:pos + ln]
            pos += ln
        elif wt == 5:
            if pos + 4 > n:
                return {}, 0
            pos += 4
        else:
            return {}, 0
    return (out, pos) if pos == n else ({}, 0)


def parse_proto_raw_bytes(raw: bytes) -> Dict[int, bytes]:
    if not raw:
        return {}
    max_off = min(128, len(raw))
    offsets = [0, 64, 32, 48, 80, 16, 8] + [o for o in range(1, max_off) if o not in (0, 64, 32, 48, 80, 16, 8)]
    for off in offsets:
        if off >= len(raw):
            continue
        m, consumed = decode_proto_raw_bytes(raw[off:])
        if consumed == len(raw) - off and m:
            return m
    return {}


def decode_proto_tree(buf: bytes, depth: int = 0) -> Tuple[Optional[Dict[int, Any]], int]:
    if not buf or depth > 14:
        return None, 0
    out: Dict[int, Any] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        key, pos = _read_varint(buf, pos)
        if key is None or key == 0:
            return None, 0
        fn = key >> 3
        wt = key & 7
        if fn == 0:
            return None, 0
        val: Any
        if wt == 0:
            v, pos = _read_varint(buf, pos)
            if v is None:
                return None, 0
            val = v
        elif wt == 1:
            if pos + 8 > n:
                return None, 0
            val = int.from_bytes(buf[pos:pos + 8], "little")
            pos += 8
        elif wt == 2:
            ln, pos = _read_varint(buf, pos)
            if ln is None or ln < 0 or pos + ln > n:
                return None, 0
            raw = buf[pos:pos + ln]
            pos += ln
            if not raw:
                val = ""
            else:
                nested, consumed = decode_proto_tree(raw, depth + 1)
                if nested is not None and consumed == len(raw):
                    val = nested
                else:
                    try:
                        s = raw.decode("utf-8")
                        val = s if "\ufffd" not in s else raw.hex()
                    except UnicodeDecodeError:
                        val = raw.hex()
        elif wt == 5:
            if pos + 4 > n:
                return None, 0
            val = int.from_bytes(buf[pos:pos + 4], "little")
            pos += 4
        else:
            return None, 0
        if fn in out:
            if not isinstance(out[fn], list):
                out[fn] = [out[fn]]
            out[fn].append(val)
        else:
            out[fn] = val
    return (out, pos) if pos == n else (None, 0)


def parse_proto_response(raw: bytes) -> Dict[int, Any]:
    if not raw:
        return {}
    max_off = min(128, len(raw))
    offsets = [0, 64] + [o for o in range(1, max_off) if o != 64]
    for off in offsets:
        if off >= len(raw):
            continue
        tree, consumed = decode_proto_tree(raw[off:])
        if tree is not None and consumed == len(raw) - off:
            return tree
    return {}


def _extract_aes_key_iv(raw_map: Dict[int, bytes]) -> Tuple[Optional[bytes], Optional[bytes]]:
    for kf, vf in ((22, 23), (24, 25), (6, 7)):
        k = raw_map.get(kf)
        v = raw_map.get(vf)
        if k and len(k) == 16 and v and len(v) == 16:
            return k, v
    return None, None


def _extract_account_id_from_jwt(jwt_token: str) -> str:
    try:
        part = jwt_token.split(".")[1]
        padded = part + "=" * (-len(part) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        aid = payload.get("account_id") or payload.get("AccountId")
        s = str(aid or "").strip()
        return s if re.match(r"^\d{5,16}$", s) else ""
    except Exception:
        return ""


def _valid_numeric_id(val: Any) -> str:
    s = str(val or "").strip()
    return s if re.match(r"^\d{5,16}$", s) and s != "0" else ""


def _build_login_fields(dev: Dict[str, Any], stable_ip: str, reg_upper: str,
                        is_ind: bool, sync_str: str, open_id: str,
                        access_token: str, ver_cfg: Dict[str, str]) -> Dict[int, Any]:
    return {
        3: sync_str, 4: "free fire", 5: 1, 7: ver_cfg["client_version"],
        8: dev["android_full"], 9: "Handheld", 10: dev["operator"],
        11: "CarrierDataNetwork", 12: 1610, 13: 720,
        14: dev["dpi"], 15: dev["cpu"], 16: dev["ram"], 17: dev["gpu"],
        18: dev["gpu_full"], 19: f"Google|{dev['uuid']}", 20: stable_ip,
        21: "en", 22: open_id, 23: "8", 24: "Handheld", 25: dev["model"],
        26: "IND" if is_ind else reg_upper, 29: access_token, 30: 1,
        41: dev["operator"], 42: dev["network"],
        57: "7428b253defc164018c604a1ebbfebdf", 60: 105308, 61: 77339,
        62: 2425, 64: 77467, 65: 105308, 66: 77467, 67: 105308,
        73: 2, 74: dev["lib_path"], 76: 1, 77: dev["apk_path"],
        78: 3, 79: 2, 81: dev["arm_bits"],
        83: ver_cfg["client_version_code"], 85: 3, 86: "OpenGLES2",
        87: 4095, 88: 8, 90: dev["city"], 91: dev["state_code"],
        92: 8275, 93: "android",
        94: "KqsHTykz1XBsfccARJSxYfdKw6dK6AInm/WiC1b9HlKGY07MKTY1Ox4IlqPSh0HL7zhh8rOXQaA5iQO8RQnaFYqWqVMogItwQCHAtpYtwIyhWJzQ",
        95: 111207, 96: '{"cur_rate":[60,90,120],"support_etc2":false}',
        97: 1, 99: "4", 100: "4",
        102: bytes.fromhex("4a00124f025c0f0231"),
        103: 1, 104: 44246, 105: 1,
        106: (
            "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87"
            if is_ind else
            "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066"
        ),
        107: "1.6168622e0868ddbd" if is_ind else "1.7808b26c4b1c200c",
    }


async def _apply_newbie_onboarding(session: aiohttp.ClientSession, jwt_token: str,
                                   srv_url: str, rel_ver: str) -> Dict[str, bool]:
    host = re.sub(r"^https?://", "", srv_url).split("/")[0]
    base_headers = {
        "authorization": f"Bearer {jwt_token}",
        "x-ga": "v1 1",
        "content-type": "application/x-www-form-urlencoded",
        "accept-encoding": "deflate, gzip",
        "releaseversion": rel_ver,
        "user-agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "accept": "*/*",
        "x-unity-version": "2022.3.47f1",
        "host": host,
    }
    p1 = aes_encrypt(build_proto({1: 1}))
    p2 = aes_encrypt(build_proto({
        1: {1: 102000037},
        2: {1: 102000037, 2: 50462976, 3: 414929892933512066, 4: 0},
        6: {1: {1: 1, 2: 102000037, 3: {1: 3, 2: SKILL_HOMOR}, 6: "PRESET 1", 7: 1}},
        11: 1,
    }))

    async def _post(path: str, payload: bytes) -> bool:
        try:
            async with session.post(f"{srv_url}{path}", headers=base_headers,
                                    data=payload, timeout=aiohttp.ClientTimeout(total=4.5)) as resp:
                await resp.read()
                return 200 <= resp.status < 300
        except Exception:
            return False

    r1, b1 = await asyncio.gather(
        _post("/GiveAccountNewbieRoles", p1),
        _post("/ClaimAvatarProficiencyAward", MINI_CLAIM_AVATAR),
    )
    await asyncio.sleep(0.12)
    r2, b2 = await asyncio.gather(
        _post("/SelectPresetLoadout", p2),
        _post("/ChooseHeadPic", MINI_CHOOSE_PIC),
    )
    return {"homer_ok": r1 and r2, "banner_ok": b1 and b2}


async def activate_account(uid: str, password: str, region: str = "BD",
                           name_prefix: str = "RAFIN-TxT") -> Dict[str, Any]:
    reg_upper = (region or "BD").upper()
    if reg_upper not in REGION_LANG:
        return {"success": False, "error": f"Invalid region. Allowed: {', '.join(REGION_LANG)}"}
    is_ind = reg_upper in ("IND", "IN")
    lang = REGION_LANG.get(reg_upper, "en")
    dev, client_ip = build_device_and_ip(uid, reg_upper)

    async with aiohttp.ClientSession() as session:
        ver_cfg = await get_version_config(session, reg_upper)
        login_base = ver_cfg["server_url"] or f"https://{LOGIN_HOST}"
        coherent_ua = (
            f"GarenaMSDK/{dev['sdk']}({dev['model']};Android {dev['android_ver']};"
            f"{lang};{reg_upper};app {ver_cfg['client_version']} {ver_cfg['client_version_code']};)"
        )

        open_id = ""
        access_token = ""
        for attempt in range(3):
            if attempt > 0:
                await asyncio.sleep(1.1 * attempt)
            if re.match(r"^\d+$", uid):
                tok_payload = json.dumps({
                    "client_id": 100067, "client_secret": HEX_KEY_STR,
                    "client_type": 2, "device_id": dev["device_id"],
                    "password": password, "response_type": "token",
                    "uid": int(uid),
                }, separators=(",", ":"))
                tok_sig = hmac.new(HEX_KEY, tok_payload.encode("utf-8"), hashlib.sha256).hexdigest()
                try:
                    async with session.post(
                        "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant",
                        method="POST",
                        headers={
                            "User-Agent": coherent_ua,
                            "Authorization": f"Signature {tok_sig}",
                            "Accept": "application/json",
                            "Accept-Encoding": "gzip",
                            "Connection": "Keep-Alive",
                            "Content-Type": "application/json; charset=utf-8",
                            "Host": "100067.connect.garena.com",
                        },
                        data=tok_payload.encode("utf-8"),
                        timeout=aiohttp.ClientTimeout(total=5.5),
                    ) as v2:
                        if v2.status == 429:
                            continue
                        v2_raw = (await v2.read()).decode("utf-8", errors="ignore")
                        if is_ban_indicator(v2_raw):
                            return {"success": False, "banned": True, "error": "Account banned / protection"}
                        try:
                            v2_json = json.loads(v2_raw)
                        except Exception:
                            v2_json = {}
                        oid = v2_json.get("data", {}).get("open_id") or v2_json.get("open_id") or ""
                        tok = v2_json.get("data", {}).get("access_token") or v2_json.get("access_token") or ""
                        if 200 <= v2.status < 300 and oid and tok:
                            open_id, access_token = oid, tok
                            break
                except Exception:
                    pass

            body = "&".join([
                f"uid={uid}", f"password={password}",
                "response_type=token", "client_type=2",
                f"client_secret={HEX_KEY_STR}", "client_id=100067",
            ])
            try:
                async with session.post(
                    "https://100067.connect.garena.com/oauth/guest/token/grant",
                    headers={
                        "Host": "100067.connect.garena.com",
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Accept-Encoding": "gzip, deflate, br",
                        "User-Agent": coherent_ua,
                    },
                    data=body.encode("utf-8"),
                    timeout=aiohttp.ClientTimeout(total=5.5),
                ) as tok_resp:
                    if tok_resp.status == 429:
                        continue
                    raw = (await tok_resp.read()).decode("utf-8", errors="ignore")
                    if is_ban_indicator(raw):
                        return {"success": False, "banned": True, "error": "Account banned / protection"}
                    try:
                        j = json.loads(raw)
                    except Exception:
                        j = {}
                    oid = j.get("open_id") or ""
                    tok = j.get("access_token") or ""
                    if 200 <= tok_resp.status < 300 and oid and tok:
                        open_id, access_token = oid, tok
                        break
            except Exception:
                pass

        if not open_id or not access_token:
            return {"success": False, "error": "Token grant failed"}

        now = datetime.now(timezone.utc)
        sync_ts = int(now.timestamp())
        sync_str = now.strftime("%Y-%m-%d %H:%M:%S")
        nickname = ((name_prefix or "RAFIN-TxT").strip() + "".join(random.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(6)))[:12]

        reg_proto = build_proto({
            1: nickname, 2: access_token, 3: open_id, 5: 102000007,
            6: 4, 7: 1, 13: 1, 14: encode_f14(open_id),
            15: lang, 16: 1, 22: FIELD_22,
        })
        try:
            async with session.post(
                f"{login_base}/MajorRegister",
                headers={
                    "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
                    "Authorization": f"Bearer {access_token}",
                    "Accept-Encoding": "deflate, gzip",
                    "X-GA": "v1 1",
                    "X-GA-SV": str(sync_ts),
                    "ReleaseVersion": ver_cfg["release_version"],
                    "Content-Type": "application/x-www-form-urlencoded",
                    "X-Unity-Version": "2022.3.47f1",
                },
                data=aes_encrypt(reg_proto),
                timeout=aiohttp.ClientTimeout(total=5.5),
            ) as mr:
                await mr.read()
        except Exception:
            pass

        fields = _build_login_fields(
            dev, client_ip, reg_upper, is_ind, sync_str, open_id, access_token, ver_cfg
        )
        payload = aes_encrypt(build_proto(fields))
        headers = {
            "User-Agent": "UnityPlayer/2022.3.47f1 (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
            "Accept": "*/*", "Accept-Encoding": "deflate, gzip",
            "X-GA-SV": str(sync_ts), "X-GA": "v1 1",
            "ReleaseVersion": ver_cfg["release_version"],
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Unity-Version": "2022.3.47f1",
        }

        try:
            async with session.post(
                f"{login_base}/MajorLogin",
                headers=headers,
                data=payload,
                timeout=aiohttp.ClientTimeout(total=5.5),
            ) as ml:
                buf = await ml.read()
                st = ml.status
        except Exception as e:
            return {"success": False, "error": f"MajorLogin network error: {e}"}

        if is_ban_indicator(buf) or st == 403:
            return {"success": False, "banned": True, "error": "Account banned / 403 on MajorLogin"}

        t = parse_proto_response(buf)
        r_raw = parse_proto_raw_bytes(buf)
        jwt_token = t.get(8) if isinstance(t.get(8), str) else ""
        if not jwt_token:
            return {"success": False, "error": f"MajorLogin HTTP {st} (no JWT)"}

        account_id = _extract_account_id_from_jwt(jwt_token) or _valid_numeric_id(t.get(1))
        if not account_id:
            return {"success": False, "error": "Missing account_id"}

        raw_srv = t.get(10) if isinstance(t.get(10), str) else ""
        srv_url = (raw_srv if raw_srv.startswith("http") else f"https://{raw_srv}").rstrip("/") if raw_srv else (
            CLIENTBP_IND if is_ind else CLIENTBP_MAIN
        )
        aes_buf, iv_buf = _extract_aes_key_iv(r_raw)
        server_time = t.get(21) if isinstance(t.get(21), int) else int(time.time())
        functional_addrs = ""
        informational_addrs = ""
        level = 2
        exp = 0

        try:
            async with session.post(
                f"{srv_url}/GetLoginData",
                headers={**headers, "Authorization": f"Bearer {jwt_token}"},
                data=payload,
                timeout=aiohttp.ClientTimeout(total=5.5),
            ) as gld:
                if 200 <= gld.status < 300:
                    gtree = parse_proto_response(await gld.read())
                    if isinstance(gtree.get(4), str) and gtree[4]:
                        nickname = gtree[4]
                    if isinstance(gtree.get(6), int):
                        level = gtree[6]
                    if isinstance(gtree.get(7), int):
                        exp = gtree[7]
                    if isinstance(gtree.get(14), str):
                        functional_addrs = gtree[14]
                    if isinstance(gtree.get(32), str):
                        informational_addrs = gtree[32]
        except Exception:
            pass

        onboard = await _apply_newbie_onboarding(session, jwt_token, srv_url, ver_cfg["release_version"])

        return {
            "success": True,
            "brand": BRAND_NAME,
            "uid": uid,
            "password": password,
            "account_id": account_id,
            "name": nickname,
            "region": reg_upper,
            "level": level,
            "exp": exp,
            "server_url": srv_url,
            "login_host": re.sub(r"^https?://", "", login_base).split("/")[0],
            "functional_addrs": functional_addrs,
            "informational_addrs": informational_addrs,
            "aes_ak": aes_buf.hex() if aes_buf else "",
            "iv_i": iv_buf.hex() if iv_buf else "",
            "server_time": server_time,
            "open_id": open_id,
            "access_token": access_token,
            "jwt_token": jwt_token,
            "homer_ok": onboard["homer_ok"],
            "banner_ok": onboard["banner_ok"],
        }


@app.get("/uid")
def api_uid():
    uid = (request.args.get("") or request.args.get("uid") or "").strip()
    password = (request.args.get("password") or "").strip()
    region = (request.args.get("region") or "BD").strip().upper()
    prefix = (request.args.get("prefix") or "RAFIN-TxT").strip()

    if not uid or not password:
        return jsonify({"success": False, "error": "uid and password required"}), 400

    res = asyncio.run(activate_account(uid, password, region, prefix))
    return jsonify(res), (200 if res.get("success") else 400)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)