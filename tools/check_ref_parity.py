#!/usr/bin/env python3
"""Automated Mednafen Saturn reference parity regression harness."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_coverage import check_test_writes, collect_warnings, parse_test_writes
from compare_ref import compare_rgb_arrays, load_rgb


@dataclass(frozen=True)
class RefCheckpoint:
    mednafen_sec: int
    astal_frame: int
    ref_rgba_sha256: str


@dataclass(frozen=True)
class RefStageCase:
    name: str
    ref_dir: str
    movie: str
    frames: int
    test_writes: tuple[str, ...]
    checkpoints: tuple[RefCheckpoint, ...]
    max_mad: float
    min_pct_exact: float
    min_pct_within_8: float
    suite: str = 'extended'


def _stage_test_writes(round_num: int, stage_num: int) -> tuple[str, ...]:
    return (
        '225:060B028A:0009',
        '225:060B028E:0009',
        '225:060B02A8:E206',
        f'225:060DBB8A:{round_num:04X}',
        f'225:060DBB8C:{stage_num:04X}',
    )


CASES: tuple[RefStageCase, ...] = (
    RefStageCase(
        name='apt',
        ref_dir='work/astal/m3-ref-mednafen-apt',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=(),
        checkpoints=(
            RefCheckpoint(23, 684, 'ca531e4ff7eb828f90e118bdedc6eb2184449ce2cefb84d37d641a49f5833d31'),
            RefCheckpoint(24, 739, 'd9d0d8988cbea48fe7c7cf4da72219c2c9e779b71986e3efef15d7942d9df493'),
            RefCheckpoint(25, 799, '622d4ddaac2283f35b159dae737641e306a8b349d59d0c04545a7da9a498cb06'),
        ),
        max_mad=2.10,
        min_pct_exact=98.10,
        min_pct_within_8=98.10,
        suite='core',
    ),
    RefStageCase(
        name='bpt',
        ref_dir='work/astal/m3-ref-mednafen-bpt',
        movie='games/astal/movies/boot.txt',
        frames=840,
        test_writes=(
            '225:060B028A:0009',
            '225:060B028E:0009',
            '225:060B02A8:E203',
        ),
        checkpoints=(
            RefCheckpoint(22, 637, '1285cbfddc242eb9930772271da0538ca72bd82614e6d78718f982793d1a482a'),
            RefCheckpoint(23, 696, '6136c765ea4f1d3f5d23641f8c418a629dc787b566321798dcbc2b0de32b3cb7'),
            RefCheckpoint(24, 756, 'dd12229894119dfd52b8bbdd2011c7d3aac16c4da57fe027f8e7f42eafcac731'),
            RefCheckpoint(25, 776, '08a1cbd33f0c08cef0e44cf06ab7d63faf6e946a534f0c61233360be356429c0'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='core',
    ),
    RefStageCase(
        name='r11',
        ref_dir='work/astal/m3-ref-mednafen-r11',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(1, 1),
        checkpoints=(
            RefCheckpoint(24, 701, 'ef61efdc17d7e4eed089480d2a89b61e922da4cfbbd97447248e2a72fc438bd6'),
            RefCheckpoint(25, 761, '24ffae08379a8def80923adcdca44ca01adc18e3c92ddfb56322def72cb3fe47'),
            RefCheckpoint(26, 821, 'e129e128c9d82576dc890b9e5a9ac3509b18a1d0b1c4bac0f345389fbf447c43'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='core',
    ),
    RefStageCase(
        name='r12',
        ref_dir='work/astal/m3-ref-mednafen-r12',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(1, 2),
        checkpoints=(
            RefCheckpoint(23, 649, '21d75b4d17eb81e510294067ba52368dc6ceb014ee903b6d76d991db883f8bae'),
            RefCheckpoint(24, 708, 'c3631f64965339439597fe7579d5ea21ab9a3bf0f3493be15e5eb499e47e94b3'),
            RefCheckpoint(25, 768, '53fbcef0a79349ad29a7c54601cc81434a1ed2090f644a760fb974cb26114899'),
            RefCheckpoint(26, 828, 'e90032e2f6a0ef0b65642b66b17ebe623052dbc63bd3acf52bdb5fa211b3ca6c'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='core',
    ),
    RefStageCase(
        name='r13',
        ref_dir='work/astal/m3-ref-mednafen-r13',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(1, 3),
        checkpoints=(
            RefCheckpoint(23, 649, '1d1b8103377cf617168f69c905b397ea14f872b2e06476793df293d3dbbd8c5e'),
            RefCheckpoint(24, 708, 'f21ced5a0c31460d9945d5ff29cd21291b529f525e3d9f5a5614b46411724bd5'),
            RefCheckpoint(25, 768, 'bd14f16b7cfdaf0f8af2c90af12304b5cdf7fb39c82c421971c974dd2654ef5a'),
            RefCheckpoint(26, 828, '7d6481f24854796c7bf84fb18b20115260664fdadd35af8f4261d04153bfdb94'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
    ),
    RefStageCase(
        name='r14',
        ref_dir='work/astal/m3-ref-mednafen-r14',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(1, 4),
        checkpoints=(
            RefCheckpoint(24, 719, '52c62d9660dcf3089350a27b4ee90a7690cc5d69e7426a3469e6fcf22a7daa04'),
            RefCheckpoint(25, 779, 'd3e87cdef38e1088595adec83bf5e6180b8bed8177d118bfa5855856dbb7dbcd'),
            RefCheckpoint(26, 839, '9d60d4b9f04e6215915904bcc03fef0430a56004e4f356e319eaca9b7656ac02'),
        ),
        max_mad=0.25,
        min_pct_exact=99.20,
        min_pct_within_8=99.20,
    ),
    RefStageCase(
        name='r21',
        ref_dir='work/astal/m3-ref-mednafen-r21',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(2, 1),
        checkpoints=(
            RefCheckpoint(23, 639, 'c6f50686b5825c6910be15d9a6b97d8b2481b5b6f5c7def15a013afc9d8773d3'),
            RefCheckpoint(24, 698, '4be25f8d52caecb4089229d632bfb933e04577d2d96ade5d8f598f880b5dd77a'),
            RefCheckpoint(25, 758, '4dbaf94cff252ee423384ee6df094633069d6a1c5a369a4e486efa745b63dc4c'),
            RefCheckpoint(26, 818, '936576303149f6e1b59abc658e7d5439e5d743126cdcffbb71bfa2ecc5d2defb'),
        ),
        max_mad=0.50,
        min_pct_exact=98.10,
        min_pct_within_8=98.10,
    ),
    RefStageCase(
        name='r22',
        ref_dir='work/astal/m3-ref-mednafen-r22',
        movie='games/astal/movies/boot.txt',
        frames=880,
        test_writes=_stage_test_writes(2, 2),
        checkpoints=(
            RefCheckpoint(22, 614, 'e5f52ee644103593cdda1c3fa2cc780f4855205ae6b2fd2bc856b2affc5a42d4'),
            RefCheckpoint(23, 674, '056549a9f9681f4646423ef31f3922f70f502b5f0918422f407f942ed4fa5415'),
            RefCheckpoint(24, 733, 'd26763aba173849154b85300f9f167ffd2b91198391694e1e6595d2b9de7679b'),
            RefCheckpoint(25, 793, '77a513599b845e4219430e416e64fcc53ca5640e08fd30a05dbf75c288a707b7'),
            RefCheckpoint(26, 853, '3f865e90ef8e1c3b920a472d473b05e5d8732169a9416ea30f86c27dc231e7f2'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='core',
    ),
    RefStageCase(
        name='r23',
        ref_dir='work/astal/m3-ref-mednafen-r23',
        movie='games/astal/movies/boot.txt',
        frames=880,
        test_writes=_stage_test_writes(2, 3),
        checkpoints=(
            RefCheckpoint(22, 616, 'b11b8b1934d2115ace0a3e547893c56ba2d7ca6a2d066641b597a859269639d2'),
            RefCheckpoint(23, 676, 'aea23755c4d63ff7e0bd6f7d53260ef219ee16a79b822a615a025edc278d53e8'),
            RefCheckpoint(24, 735, 'e0c62d7afdcd6e97a7e64e4549cc954fd91ae2f12406aecc7d64b860bac81776'),
            RefCheckpoint(25, 795, '9b3aac8491b8ceaa150c8e162151149e7150353df361ebe52f0b497b1f38dfe7'),
            RefCheckpoint(26, 855, '7d081dd6d1b9b1b66516e5babb22afb429e85a9f9f4021e496697ea81dfb41dc'),
        ),
        max_mad=0.01,
        min_pct_exact=99.30,
        min_pct_within_8=100.0,
    ),
    RefStageCase(
        name='r24',
        ref_dir='work/astal/m3-ref-mednafen-r24',
        movie='games/astal/movies/boot.txt',
        frames=880,
        test_writes=_stage_test_writes(2, 4),
        checkpoints=(
            RefCheckpoint(22, 607, 'c0b31ce70550a8c1e4cecf01f2445af35c826032193e940f9519a64a703e9e82'),
            RefCheckpoint(23, 667, '19978e144fafdf6e087e71399221a7cbd72007b59e95271ee0317c4736e86bcf'),
            RefCheckpoint(24, 726, 'a933086e9bc3353835d184c569e21fb063d462b1ec690d63a694c43f7269abce'),
            RefCheckpoint(25, 786, 'd655f7c0158c818d440d6979b29f8fc08805b11c111f43c3a0e0090b1b72caab'),
            RefCheckpoint(26, 846, '1bad829d2d5cda6b9e7575c38dc681e9b79d9a08e6ef019b58800f1396cf2cd1'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
    ),
    RefStageCase(
        name='r31',
        ref_dir='work/astal/m3-ref-mednafen-r31',
        movie='games/astal/movies/boot.txt',
        frames=880,
        test_writes=_stage_test_writes(3, 1),
        checkpoints=(
            RefCheckpoint(22, 613, '0d10548e101e6bd874c8915a8ea602307dda69052ad77927234ee1897943c221'),
            RefCheckpoint(23, 673, '071db0e86974781afaad28a8704c1c90c031ddd36209ad56d385f6bb407a6b2f'),
            RefCheckpoint(24, 732, '4dd77e25a9338f0b12f97d2110f6abb8e9bf75c12775026c525f813f98043cdb'),
            RefCheckpoint(25, 792, '805c24099c09699dd969f92e0e396e4a4c060b79f2a1b0af0e33e9f9654c0e69'),
            RefCheckpoint(26, 852, 'bf6ffeebb14ab702f9d47b87880efd526d9ca23aa99c1ecfad44f564b5413b03'),
        ),
        max_mad=0.01,
        min_pct_exact=99.50,
        min_pct_within_8=100.0,
        suite='core',
    ),
    RefStageCase(
        name='r33',
        ref_dir='work/astal/m3-ref-mednafen-r33',
        movie='games/astal/movies/boot.txt',
        frames=880,
        test_writes=_stage_test_writes(3, 3),
        checkpoints=(
            RefCheckpoint(22, 621, '797ede02e0e29c8aa188e354f1f0a15aa58a6efcf71b256b140cfb188865246f'),
            RefCheckpoint(23, 681, 'e415710886d5f70f4b3b7e1b751ad274ade1668fe1fba5913b0e2981f413cd93'),
            RefCheckpoint(24, 740, '103422313b8fc9e572455babaaa4f716bb3b07157190987459f6368a54f1c185'),
            RefCheckpoint(25, 800, '59ac491ed43c282bad4e91a55d96c429ea09d0ba80a15372b661074b959912f3'),
            RefCheckpoint(26, 860, '3db23f113f8decb688c13dca8330ce9fd6aedd5a79f9227b7ef6775616f04754'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
    ),
    RefStageCase(
        name='r41',
        ref_dir='work/astal/m3-ref-mednafen-r41',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(4, 1),
        checkpoints=(
            RefCheckpoint(23, 637, '298d72650eab4706cf15e671b2748222ff066355dc3ce0cdcf3331cf948134d8'),
            RefCheckpoint(24, 696, '8f9e7fa7faea9b510d80ac7d1c045a267da142b231109dbfdce39c845fabfc76'),
            RefCheckpoint(25, 755, '95f9ebb193fdba0d311e9524a5fc4d14abb662339e3cb38c42daa1284c8f7af7'),
            RefCheckpoint(26, 816, 'c80c4c2a6be60cd78f6ce24d463343311faf8ffcbfa949b1bd101df0eac08cea'),
        ),
        max_mad=0.35,
        min_pct_exact=98.40,
        min_pct_within_8=98.40,
    ),
    RefStageCase(
        name='r42',
        ref_dir='work/astal/m3-ref-mednafen-r42',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(4, 2),
        checkpoints=(
            RefCheckpoint(24, 692, '2de781af1aa9a820a949e8227c2285d0f7ff8a6b0812f451696fb1c357ce3fbf'),
            RefCheckpoint(25, 753, 'faa954f3e59d4213a18dc5bfe8bc95c321834fd2c3d57133e70ffadc74a56516'),
            RefCheckpoint(26, 813, '030877e5541e28eef424d03e605359efed71a845e96e0eaa4e5dcb4b6cd7cf1f'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
    ),
    RefStageCase(
        name='r43',
        ref_dir='work/astal/m3-ref-mednafen-r43',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(4, 3),
        checkpoints=(
            RefCheckpoint(22, 588, '83e944a6675235359eb7e2fbf3c8de208817142554b2eb5a49fdaeb869663f14'),
            RefCheckpoint(23, 648, '5686e2848f813002138c71dfea9e18602fec3dcd249cccb1cc11adff303af05d'),
            RefCheckpoint(24, 708, '52af3a624f8b91828685859a4b9bdbb61c6ada01ec6b57500a7e8ced9a22e124'),
            RefCheckpoint(25, 767, 'f94077494c777544a8f3634f95e27d6a216c435b1a6aa85bd239277f9ec16efd'),
            RefCheckpoint(26, 828, '3691d48d53026da62b3dd0aed31eb24f4671f146527a9c9ad9d920efaf746367'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
    ),
    RefStageCase(
        name='r51',
        ref_dir='work/astal/m3-ref-mednafen-r51',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(5, 1),
        checkpoints=(
            RefCheckpoint(24, 697, '6d279ffa1c506a387aa4823b9839b055c6a8912e7d38b08907bf15488f76d1c2'),
            RefCheckpoint(25, 758, 'e104323b428f0859c426144eb154e8bf260ef5057ab6fa348a552934a785cf6b'),
            RefCheckpoint(26, 818, '21e9b7f6adfc65dab295d045e3f9afd31d45a7783ee08673bdb82d5257601254'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
    ),
    RefStageCase(
        name='r53',
        ref_dir='work/astal/m3-ref-mednafen-r53',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(5, 3),
        checkpoints=(
            RefCheckpoint(22, 586, 'a02abc1aaffec5b3b18615d7d88b6ab57f500e1a3ca640999d93f220e4504652'),
            RefCheckpoint(23, 646, 'bb22083f9c710540fa6cd932c05282cff796f13b089a08d4ce388489e6508f56'),
            RefCheckpoint(24, 704, 'de16d5d62550e56090dff6a79192d2d2dbd9ae723d51fa0e6a5564e1bcd4852a'),
            RefCheckpoint(25, 764, 'd75f2000ca701e29fbeb2cc2a4a9a41f8f09dc72c20031fb06ad7ebc374c036b'),
            RefCheckpoint(26, 824, '2dba35fa2b64931fb6e6ae1136bcdc0ceecd15097b501aea4d374d1da73237c2'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
    ),
    RefStageCase(
        name='r64',
        ref_dir='work/astal/m3-ref-mednafen-r64',
        movie='games/astal/movies/boot.txt',
        frames=860,
        test_writes=_stage_test_writes(6, 4),
        checkpoints=(
            RefCheckpoint(22, 592, '60e1a38d53c330fccf62d548aa5d4f92758308b2b78cec2a2f8697f4a900337c'),
            RefCheckpoint(23, 652, 'f376a85eedf75c2200386fb7be6cc8099ecf19cf2a776628f2db18fc29e6916f'),
            RefCheckpoint(24, 711, '78a20566a9194451cc77c7b8b6e4b3bfe2d89ae18f630212ca0941e8b0003970'),
            RefCheckpoint(25, 771, '92f53e7c62974a3bcbfc5b4ec49de184027a5bf1b49b1d71129daf6844643bfa'),
            RefCheckpoint(26, 831, 'e14b4d200d1a31b5635af4b89575f69e921f756c2bd3591bb66f3dac78bd3dfe'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='core',
    ),
)


def select_cases(suite: str, names: list[str]) -> list[RefStageCase]:
    if names:
        by_name = {c.name: c for c in CASES}
        missing = [n for n in names if n not in by_name]
        if missing:
            raise ValueError(f'Unknown case(s): {", ".join(missing)}')
        return [by_name[n] for n in names]
    if suite == 'core':
        return [c for c in CASES if c.suite == 'core']
    return list(CASES)


def png_rgba_sha256(path: Path) -> str:
    arr = np.asarray(Image.open(path).convert('RGBA'), dtype=np.uint8)
    return hashlib.sha256(arr.tobytes()).hexdigest()


def _resolve_ref_png(ref_dir: Path, mednafen_sec: int) -> Path:
    frames_png = ref_dir / 'frames' / f'sec-{mednafen_sec:03d}.png'
    if frames_png.exists():
        return frames_png
    return ref_dir / f'sec-{mednafen_sec:03d}.png'


def validate_capture_metadata(ref_dir: Path, checkpoints: tuple[RefCheckpoint, ...]) -> tuple[dict, list[str]]:
    errors = []
    meta_path = ref_dir / 'capture.json'
    if not meta_path.exists():
        return {}, [f'missing Mednafen capture metadata: {meta_path}']
    try:
        meta = json.loads(meta_path.read_text())
    except Exception as exc:
        return {}, [f'invalid capture.json ({meta_path}): {exc}']

    codec = meta.get('codec')
    if codec not in ('cscd', 'png'):
        errors.append(f'unexpected capture codec: {codec!r}')
    vs = meta.get('video_stream') or {}
    if int(vs.get('width', 0)) <= 0 or int(vs.get('height', 0)) <= 0:
        errors.append(f'invalid video_stream dimensions in capture.json: {vs}')
    if meta.get('mov_deleted') is False:
        errors.append('capture.json reports mov_deleted=False')
    extracted_count = int(meta.get('extracted_frames', len(meta.get('extracted_pngs') or ())))
    if extracted_count <= 0:
        errors.append(f'capture.json reports no extracted frames ({extracted_count})')
    extracted = set(meta.get('extracted_pngs') or ())
    for cp in checkpoints:
        png_name = f'sec-{cp.mednafen_sec:03d}.png'
        if extracted and png_name not in extracted:
            errors.append(f'sec-{cp.mednafen_sec:03d}.png not listed in capture.json extracted_pngs')
    return meta, errors


def evaluate_log(log_text: str, expected_test_writes: list[str]) -> list[str]:
    errors = []
    warns = collect_warnings(log_text)
    if warns:
        errors.append(f'runtime warnings: {warns[:3]}')
    try:
        check_test_writes(log_text, list(expected_test_writes))
    except RuntimeError as exc:
        errors.append(str(exc))
    return errors


def evaluate_checkpoints(case: RefStageCase, ref_dir: Path, cand_dir: Path, diff_dir: Path | None = None):
    results = []
    errors = []
    _, meta_errors = validate_capture_metadata(ref_dir, case.checkpoints)
    errors.extend(meta_errors)

    for cp in case.checkpoints:
        ref_png = _resolve_ref_png(ref_dir, cp.mednafen_sec)
        cand_png = cand_dir / f'f-{cp.astal_frame:06d}.png'
        tag = f'sec-{cp.mednafen_sec:03d}@f-{cp.astal_frame:06d}'
        if not ref_png.exists() or not cand_png.exists():
            errors.append(f'{tag}: missing PNG ({ref_png.exists()=}, {cand_png.exists()=})')
            continue

        ref_arr = load_rgb(ref_png)
        cand_arr = load_rgb(cand_png)
        if ref_arr.shape != (224, 320, 3) or cand_arr.shape != (224, 320, 3):
            errors.append(f'{tag}: unexpected dimensions ref={ref_arr.shape} cand={cand_arr.shape}')
            continue
        if int(ref_arr.max()) == 0 or int(cand_arr.max()) == 0:
            errors.append(f'{tag}: all-black frame')
            continue

        ref_sha = png_rgba_sha256(ref_png)
        cand_sha = png_rgba_sha256(cand_png)
        if ref_sha != cp.ref_rgba_sha256:
            errors.append(f'{tag}: reference RGBA SHA-256 mismatch ({ref_sha} != {cp.ref_rgba_sha256})')

        metrics = compare_rgb_arrays(ref_arr, cand_arr)
        exact_px = int(np.all(ref_arr == cand_arr, axis=2).sum())
        total_px = int(ref_arr.shape[0] * ref_arr.shape[1])
        pct_exact = round(exact_px * 100.0 / total_px, 4)

        metrics['mednafen_sec'] = cp.mednafen_sec
        metrics['astal_frame'] = cp.astal_frame
        metrics['exact_pixels'] = exact_px
        metrics['total_pixels'] = total_px
        metrics['pct_exact'] = pct_exact
        metrics['ref_rgba_sha256'] = ref_sha
        metrics['cand_rgba_sha256'] = cand_sha

        cp_failed = False
        if metrics['mad'] > case.max_mad:
            errors.append(f'{tag}: MAD {metrics["mad"]:.4f} > {case.max_mad:.4f}')
            cp_failed = True
        if pct_exact < case.min_pct_exact:
            errors.append(f'{tag}: pct_exact {pct_exact:.4f}% < {case.min_pct_exact:.4f}%')
            cp_failed = True
        if metrics['pct_within_8'] < case.min_pct_within_8:
            errors.append(f'{tag}: pct_within_8 {metrics["pct_within_8"]:.3f}% < {case.min_pct_within_8:.3f}%')
            cp_failed = True

        if cp_failed and diff_dir is not None:
            diff_dir.mkdir(parents=True, exist_ok=True)
            vis = np.clip(np.abs(cand_arr - ref_arr) * 4, 0, 255).astype(np.uint8)
            Image.fromarray(vis, mode='RGB').save(
                diff_dir / f'diff-sec-{cp.mednafen_sec:03d}-f-{cp.astal_frame:06d}.png'
            )
        results.append(metrics)
    return results, errors


def _run_candidate(exe: Path, disc: Path, case: RefStageCase, out_dir: Path, timeout: int, keep_all_frames: bool):
    out_dir.mkdir(parents=True, exist_ok=True)
    step = int(np.gcd.reduce([cp.astal_frame for cp in case.checkpoints]))
    env = {k: v for k, v in os.environ.items() if not k.startswith('SATRECOMP_')}
    for key in ('DISPLAY', 'WAYLAND_DISPLAY'):
        env.pop(key, None)
    env['SDL_AUDIODRIVER'] = 'dummy'
    env['SDL_VIDEODRIVER'] = 'dummy'
    if case.test_writes:
        env['SATRECOMP_TEST_WRITES'] = ','.join(parse_test_writes(case.test_writes, case.frames))

    cmd = [
        str(exe),
        '--disc', str(disc),
        '--movie', str(case.movie),
        '--headless', '--mute',
        '--frames', str(case.frames),
        '--video', 'software',
        '--settings', str(out_dir / 'settings.ini'),
        '--backup', str(out_dir / 'backup.bin'),
        '--shot-every', f'{step}:{out_dir / "f-"}',
    ]
    proc = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout)
    log_text = proc.stdout or ''
    (out_dir / 'run.log').write_text(log_text)
    if not keep_all_frames:
        keep_names = {f'f-{cp.astal_frame:06d}.png' for cp in case.checkpoints}
        for png in out_dir.glob('f-*.png'):
            if png.name not in keep_names:
                png.unlink(missing_ok=True)
    if proc.returncode != 0:
        raise RuntimeError(f'{case.name} exited with code {proc.returncode}')
    return log_text


def run_case(exe: Path, disc: Path, case: RefStageCase, root_out: Path, timeout: int, diff_on_fail: bool, keep_all_frames: bool = False):
    case_dir = root_out / case.name
    cand_dir = case_dir / 'cand'
    ref_dir = Path(case.ref_dir)
    expected_tw = parse_test_writes(case.test_writes, case.frames) if case.test_writes else []
    errors = []
    log_text = ''
    try:
        log_text = _run_candidate(exe, disc, case, cand_dir, timeout, keep_all_frames)
    except Exception as exc:
        errors.append(str(exc))
    if log_text:
        errors.extend(evaluate_log(log_text, expected_tw))
    diff_dir = (case_dir / 'diff') if diff_on_fail else None
    checkpoints, cp_errors = evaluate_checkpoints(case, ref_dir, cand_dir, diff_dir=diff_dir)
    errors.extend(cp_errors)
    return {
        'name': case.name,
        'ref_dir': case.ref_dir,
        'movie': case.movie,
        'frames': case.frames,
        'passed': len(errors) == 0,
        'errors': errors,
        'checkpoints': checkpoints,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disc', type=Path, default=Path('versions/Astal (USA) (3S)/Astal (USA) (3S).cue'))
    parser.add_argument('--exe', type=Path, default=Path('build/astal-dev/astal'))
    parser.add_argument('--suite', choices=('core', 'extended'), default='core')
    parser.add_argument('--case', action='append', default=[], dest='cases')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=180)
    parser.add_argument('--out', type=Path, default=Path('work/astal'))
    parser.add_argument('--diff-on-fail', action='store_true')
    parser.add_argument('--keep-all-frames', action='store_true')
    args = parser.parse_args(argv)

    cases = select_cases(args.suite, args.cases)
    args.out.mkdir(parents=True, exist_ok=True)
    run_dir = Path(tempfile.mkdtemp(prefix='ref-parity-', dir=args.out))
    workers = max(1, min(args.jobs, len(cases)))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(
            lambda c: run_case(args.exe, args.disc, c, run_dir, args.timeout, args.diff_on_fail, args.keep_all_frames),
            cases,
        ))
    passed = all(r['passed'] for r in results)
    total_cps = sum(len(r['checkpoints']) for r in results)
    worst_mad = max((c['mad'] for r in results for c in r['checkpoints']), default=0.0)
    min_exact = min((c['pct_exact'] for r in results for c in r['checkpoints']), default=0.0)
    report = {
        'passed': passed,
        'suite': args.suite,
        'stages_tested': len(results),
        'total_checkpoints': total_cps,
        'worst_mad': round(worst_mad, 4),
        'min_pct_exact': round(min_exact, 4),
        'cases': results,
    }
    report_path = run_dir / 'report.json'
    report_path.write_text(json.dumps(report, indent=2) + '\n')
    for r in results:
        status = 'PASS' if r['passed'] else 'FAIL'
        summary = ', '.join(
            f"sec-{c['mednafen_sec']:03d}@f{c['astal_frame']} exact={c['pct_exact']:.2f}% mad={c['mad']:.4f}"
            for c in r['checkpoints']
        )
        print(f"{status} {r['name']}: {summary}" + (f" | errors={r['errors']}" if r['errors'] else ''))
    print(f'Summary: stages={len(results)} checkpoints={total_cps} min_exact={min_exact:.2f}% worst_mad={worst_mad:.4f}')
    print(f'Report: {report_path}')
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
