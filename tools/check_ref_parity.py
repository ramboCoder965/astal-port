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


def _mode_test_writes(mode: int, pokes: tuple[str, ...] = ()) -> tuple[str, ...]:
    """Frame-225 writes matching capture_mednafen.py --jump-mode MODE [--poke ADDR:VALUE ...]."""
    return (
        '225:060B028A:0009',
        '225:060B028E:0009',
        f'225:060B02A8:E2{mode:02X}',
    ) + tuple(f'225:{p}' for p in pokes)


# Mode-05 stage-select start: 060dbcb8/060dbcb4 nonzero make mode 05 state 0 copy 060dbcbc into the
# stage-table ordinal 060dbd28 (A0SYS 060b1726). Ordinal 16 is the R91 row (flag 4), which mode 05
# state 1 turns into state 0x0e (R96 ending) followed by state 0x0f (R97 credits).
STAGE_SELECT_POKES = ('060DBCBA:0001', '060DBCB6:0001')
# Low word of 060dbbbc: mode 05/06 state 2 reports the running stage as cleared (060dbd2c=1).
FORCED_CLEAR_POKE = '060DBBBE:0001'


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
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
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
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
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
        max_mad=0.0,
        min_pct_exact=100.0,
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
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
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
    # Scenes beyond the 18-stage extended suite (Mednafen captures in work/astal/m3-final/ref-*).
    RefStageCase(
        name='r19',
        ref_dir='work/astal/m3-final/ref-r19',
        movie='games/astal/movies/boot.txt',
        frames=3384,
        test_writes=_stage_test_writes(1, 9),
        checkpoints=(
            RefCheckpoint(22, 610, '674eee123a27e9e99ccf750839521752ffdf6ce736ea38bbc4023eb9f37a1200'),
            RefCheckpoint(24, 731, '3daa38cb16d89e8ce7444712fd380e140845f0b1ba1492ed4f7f3f78ec3e9ae7'),
            RefCheckpoint(26, 851, 'a22dfd2cf4df8ca8f3dd3ed9d5b4bb8416768a43f2eb1553da847d3ed8b1d744'),
            RefCheckpoint(30, 1090, '917886b504c931bb6a59954f044fdf9b5aabf4d0228793d3be76c0aa2a740131'),
            RefCheckpoint(40, 1689, '5ce08714638682a978213f7d9e07a1bdc09d3d9916f02498bc707c52be2477da'),
            RefCheckpoint(50, 2286, '5e03023c0a5211ebc2e1dd75875bb0145a01a8201e7af15b6655529b7eb88631'),
            RefCheckpoint(60, 2885, 'd6f90e56e3e0d85c3cb852843f264fef4f63092af4c6ed8ee05a7dc3ba0c8ecd'),
            RefCheckpoint(68, 3364, '0e25aea2beecfacd01f93c4bdaea0150b6799aaaa3bafcfee11f180f8c332eca'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r29',
        ref_dir='work/astal/m3-final/ref-r29',
        movie='games/astal/movies/boot.txt',
        frames=3383,
        test_writes=_stage_test_writes(2, 9),
        checkpoints=(
            RefCheckpoint(22, 611, 'ea4a4ba34c1cf75a245162ad98dbfbb0c9d43331e71aad6cc0fc58c1f3cac96a'),
            RefCheckpoint(24, 730, '54f851f1f3950345e5a23a9593584525f31a4bb4f34d0282e8683ef696212b0b'),
            RefCheckpoint(26, 850, '3a9aa4539a8d3631506ecf01494ad5bb6aeb507510be372270eaabb2cdf34df9'),
            RefCheckpoint(30, 1089, '3e02ba41b4af7af9b29ead22f534c6f4a8f0d3e763c356232c6009938784a24d'),
            RefCheckpoint(40, 1688, '2cf8199a89ea644900a8580963d21f28beefc59d4baf6ec447322506fdc6bd0d'),
            RefCheckpoint(50, 2284, '32dff21e7f4439c925c6684c3cbd92dbb63605d411a0f31dba67e5afbd3bb151'),
            RefCheckpoint(60, 2884, '3186868d470d67737897e5264162a9b740befa98691a937682cd219987e2c337'),
            RefCheckpoint(68, 3363, '8cc3e60ac60bf8687505c7bc4d43e228fb52e7772602b2ced65a5291b919cf2f'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r39',
        ref_dir='work/astal/m3-final/ref-r39',
        movie='games/astal/movies/boot.txt',
        frames=3382,
        test_writes=_stage_test_writes(3, 9),
        checkpoints=(
            RefCheckpoint(22, 610, 'f5e3c46f1df7be219fa34ba7c09c936a695f262785f196d251d6227befa0d171'),
            RefCheckpoint(24, 729, 'bc6aee40f7ce04ef58532d310a345b5c3bac216379db55b09cc0b2d6a4529b9c'),
            RefCheckpoint(26, 849, 'd696eabbee5ac63e752b4c9b8909cfec5b346719b0638c335c833a1823cb59bc'),
            RefCheckpoint(30, 1088, 'd4c79750b02be909e5df62271dd53fb679558f275ae3ee47e506bb57d8aa3588'),
            RefCheckpoint(40, 1687, '47fde7804a1b6c4f6c460400d94adbda6723b4e613c4d477e0e2939afea68fa8'),
            RefCheckpoint(50, 2283, 'dec1b3e31d933437285a736af76babfe5e5daa3b5430b382340648eb3a591f9b'),
            RefCheckpoint(60, 2883, '2964911852f7ffe62b5eb6977744fd9b69f07b69fbb9aeab7b48e4c81e9af5c6'),
            RefCheckpoint(68, 3362, 'df30517844f5d66700ef0be3231922d4c3d7f6bb016c61a8b3a093b3a506e318'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r49',
        ref_dir='work/astal/m3-final/ref-r49',
        movie='games/astal/movies/boot.txt',
        frames=3379,
        test_writes=_stage_test_writes(4, 9),
        checkpoints=(
            RefCheckpoint(22, 607, 'f30db2373ade2514eb90a0eafedc494b5d424bef1fc55d623a816fbc67436c11'),
            RefCheckpoint(24, 724, '8e9657088e23d8af586a45076aa06b6cd39f7aefb84d4818fa6b115e82ddbdf1'),
            RefCheckpoint(26, 846, 'ca480d2a1c2a53eae0b4208b759e1c95baf53589bdeaa5ade657df42be6494a1'),
            RefCheckpoint(30, 1085, '235947da23bf80dadd5f0041dae52b01f2d55f40e544d76564a02e797b8b74b9'),
            RefCheckpoint(40, 1684, '3eaeb9d372956d7ed2aa5d2b4a1026c5ec12c0e6bc1773d6354936a00899ce3c'),
            RefCheckpoint(50, 2282, '9c100a48e08334b86742b04c5a0934b5131dc20e4e2da23f59beaf4acd42a840'),
            RefCheckpoint(60, 2880, '3213db83199053ced9d69152d9feeae273f478d378574ae7dc07887779e554d2'),
            RefCheckpoint(68, 3359, 'ff6100baae2701bdf5118304df54d0484e05ecffe03ef880444134a73c731717'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r91',
        ref_dir='work/astal/m3-final/ref-r91',
        movie='games/astal/movies/boot.txt',
        frames=1367,
        test_writes=_stage_test_writes(9, 1),
        checkpoints=(
            RefCheckpoint(22, 607, 'b872ddd287405431433c7d00c8be487602e777bda8f9dc7bb6a6ae950455b8ad'),
            RefCheckpoint(24, 723, 'e9763203aee7de22b7b702c6a5d7f53d86578673695aa814c064715f32427af3'),
            RefCheckpoint(26, 847, '312aea6dab8b275ae0d0633566f22fbabf7cbb5c1c0820b1fa61614a3c2a0cf0'),
            RefCheckpoint(30, 1053, 'b2255f7498873c6d4c7b37d4bf46221b70123d6523be8572c8b8ef99f29f0cd8'),
            RefCheckpoint(35, 1347, '16f8d3494edc494a21ece69a52443ee507e2998e7cf959ea6cbd2bede0456c80'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r94',
        ref_dir='work/astal/m3-final/ref-r94',
        movie='games/astal/movies/boot.txt',
        frames=1617,
        test_writes=_stage_test_writes(9, 4),
        checkpoints=(
            RefCheckpoint(22, 613, '0903f8ebf44492562fb3d0bc60c99decf4a7cb79c0c2f58b40b914c05da28990'),
            RefCheckpoint(24, 731, '6d5f7bf33add895ff1898d7fb939932c8067ea26eb1440b60744667de8a71d29'),
            RefCheckpoint(26, 852, '1b461f86977a356ef938b5828e67ea3d9a4abee405fd7b35daa7b1570eb72dc8'),
            RefCheckpoint(30, 1089, 'dbdfe900ed14ec5f607d02b5e702717f625f457057f3f7821e3e475e263c8f0c'),
            RefCheckpoint(35, 1343, '89646e3ecab1e25e53eda5dbc02178c05c33374c8a9353496dc7c998f78117fd'),
            RefCheckpoint(40, 1597, '89646e3ecab1e25e53eda5dbc02178c05c33374c8a9353496dc7c998f78117fd'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r95',
        ref_dir='work/astal/m3-final/ref-r95',
        movie='games/astal/movies/boot.txt',
        frames=3377,
        test_writes=_stage_test_writes(9, 5),
        checkpoints=(
            RefCheckpoint(22, 605, 'e3e0a141625b9b27f7de621731d49a07a953d15cb72192799ec7529c52b59ea1'),
            RefCheckpoint(24, 724, '89781d36dce0f9bb927a8eb26750e43c64eaa737273cc30d5d2c3797b3820dd9'),
            RefCheckpoint(26, 844, '1ace1802c0cfa637d356345d143b8fe02d7a61e5193d01d34dc49b8d4fbeccaa'),
            RefCheckpoint(30, 1083, 'fbe46ba262d0d788ddcc11ec917e7eb28aa2e8caf1f453ccd39429f646b620c5'),
            RefCheckpoint(40, 1682, 'a6abfa3fd1fee84bb1df3e53b9e3497ad3e7fa49d42ef088fff3e430add1a04c'),
            RefCheckpoint(50, 2280, '72b6b20bde02fba96836cbff6edb07f9edd48bf83cf73fe3f6ca5f1fc429eaf5'),
            RefCheckpoint(60, 2878, '7568b383465b1e46f8f925413de7e55493bbc46f086a788d92cdcaac9c14a795'),
            RefCheckpoint(68, 3357, '4bcf01e135ee328551d258ab51a895fbdcd56c53425a5828b5a71d5cb873bcff'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r96',
        ref_dir='work/astal/m3-final/ref-r96',
        movie='games/astal/movies/boot.txt',
        frames=4375,
        test_writes=_stage_test_writes(9, 6),
        checkpoints=(
            RefCheckpoint(24, 705, '13505653fa5aab8f1dff00ad792ebd24b8f21822c7b874acd46757a30b07b240'),
            RefCheckpoint(26, 825, 'dd26ff8adb8b3791129ba0160d305e34e794eae8f7cf317fc910ef3b7f988987'),
            RefCheckpoint(30, 1064, '5e2dbb9e0c798a99a65ca2a0ecf86944aef5c11ed1337f8d98a103e10ad60ce0'),
            RefCheckpoint(40, 1663, '482c27da9e325d4a354f39a4156016d820d3eae5fb246cca63bbaf03dfb93b13'),
            RefCheckpoint(50, 2261, '1164a34205d36235746374dfc8366000624bd0f838ab4800de8b8ce0429eba0c'),
            RefCheckpoint(60, 2859, 'cfc0624001b27eba8752cbb8ce1c80175f4fe02ec4884cb223d19eca97f9dc47'),
            RefCheckpoint(70, 3457, '935d8b4b3d10ae09185af0f140663d9ed4789d8848bf4573903be8a73ebd4257'),
            RefCheckpoint(85, 4355, '29ec9a7bf5b7ae2fd3febe6bbf3674de0f7cd5bb8520ec5c5fc3633cde28edd3'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r97',
        ref_dir='work/astal/m3-final/ref-r97',
        movie='games/astal/movies/boot.txt',
        frames=2584,
        test_writes=_stage_test_writes(9, 7),
        checkpoints=(
            RefCheckpoint(22, 590, '01a6d9b020a2f3a84d7a88320ad5dc4cbede735528c855fe67b0a4c6f40e9715'),
            RefCheckpoint(24, 665, 'bdb0aeecab701da52e65b17b3160a1bfa18d5f42ae003b07ea320dea84cad02c'),
            RefCheckpoint(26, 827, '1052c191f4329f26e66fc5b6b67c95c4a987298de5a442202106e4f6bc1df217'),
            RefCheckpoint(30, 1067, '291040b063680c5b0d2e092e43ff3965e4497af94178bd9ea7f866c05e560f42'),
            RefCheckpoint(35, 1367, 'c6f6647e0267307bf85165445787222cc972940062ec97b7230730994868d58d'),
            RefCheckpoint(40, 1667, 'a2201f966a6f7ddd190ea4611677dcb0a6073da4f999ba8366ff26b419b3c54f'),
            RefCheckpoint(45, 1964, '40ce984348ed267916ff5da9d65b1512bf312149dc8ad13aa0e6d92faf5e8412'),
            RefCheckpoint(50, 2264, '1ea7921006d0303ff53cc1b10ee042491dda4eee024142d15c5338b9a6addede'),
            RefCheckpoint(55, 2564, 'fb5f807ad04be821fb412011c815d4ff69c4a702bf736a0aba5d7e8d8b390b56'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='mode04-tit',
        ref_dir='work/astal/m3-final/ref-m04',
        movie='games/astal/movies/boot.txt',
        frames=392,
        test_writes=_mode_test_writes(4),
        checkpoints=(
            RefCheckpoint(22, 372, '846d59e7533cfbeea159508ed3f0642f72d61e0e145d9402746f564981ce360a'),
            RefCheckpoint(24, 372, '846d59e7533cfbeea159508ed3f0642f72d61e0e145d9402746f564981ce360a'),
            RefCheckpoint(26, 372, '846d59e7533cfbeea159508ed3f0642f72d61e0e145d9402746f564981ce360a'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='mode08-title',
        ref_dir='work/astal/m3-final/ref-m08',
        movie='games/astal/movies/boot.txt',
        frames=1296,
        test_writes=_mode_test_writes(8),
        checkpoints=(
            RefCheckpoint(22, 613, '0903f8ebf44492562fb3d0bc60c99decf4a7cb79c0c2f58b40b914c05da28990'),
            RefCheckpoint(24, 731, '6d5f7bf33add895ff1898d7fb939932c8067ea26eb1440b60744667de8a71d29'),
            RefCheckpoint(26, 852, '1b461f86977a356ef938b5828e67ea3d9a4abee405fd7b35daa7b1570eb72dc8'),
            RefCheckpoint(28, 970, '71ed9f5dc1ce93d5d2caae084e8b38140e85a98d8345e6e53c5ae33fc7ae6aae'),
            RefCheckpoint(30, 1089, 'dbdfe900ed14ec5f607d02b5e702717f625f457057f3f7821e3e475e263c8f0c'),
            RefCheckpoint(35, 1276, '89646e3ecab1e25e53eda5dbc02178c05c33374c8a9353496dc7c998f78117fd'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='mode09-logo',
        ref_dir='work/astal/m3-final/ref-m09',
        movie='games/astal/movies/boot.txt',
        frames=2555,
        test_writes=_mode_test_writes(9),
        checkpoints=(
            RefCheckpoint(22, 607, 'b872ddd287405431433c7d00c8be487602e777bda8f9dc7bb6a6ae950455b8ad'),
            RefCheckpoint(24, 723, 'e9763203aee7de22b7b702c6a5d7f53d86578673695aa814c064715f32427af3'),
            RefCheckpoint(26, 847, '312aea6dab8b275ae0d0633566f22fbabf7cbb5c1c0820b1fa61614a3c2a0cf0'),
            RefCheckpoint(28, 967, '4a43f424add9fdde5cebe9a95f78e291befa9ede9e515db5f4afab483ea93590'),
            RefCheckpoint(30, 1053, 'b2255f7498873c6d4c7b37d4bf46221b70123d6523be8572c8b8ef99f29f0cd8'),
            RefCheckpoint(35, 1347, '16f8d3494edc494a21ece69a52443ee507e2998e7cf959ea6cbd2bede0456c80'),
            RefCheckpoint(40, 1638, '7b02a8dd15670e467e12b03e9bd98cfe2e6c3f14c6170f042e80be17e8657e33'),
            RefCheckpoint(45, 1937, 'ef58ccc4ed370e2e64b91e9d3a150d63b913eb52eaedb6575dc843eb3da860be'),
            RefCheckpoint(50, 2232, 'cab88f6691d44a8378ad819b6b24bbbd9a0a030105118ac097019bebc5819310'),
            RefCheckpoint(55, 2535, '7896cc4056c5ab3d295fcb4316e6e30ee4d733942288c57380085ce74c71b3bc'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='mode07-autodemo',
        ref_dir='work/astal/m3-final/ref-m07',
        movie='games/astal/movies/boot.txt',
        frames=3268,
        test_writes=_mode_test_writes(7),
        checkpoints=(
            RefCheckpoint(25, 762, '09b51db0fe6c1815e9ed2b02e3ffb54fd025fca368693004b3b546ac388ade65'),
            RefCheckpoint(27, 878, 'a00c829b2b716e369af1a0ae62d63a1990cbf14b8e9115c04a4254ecf856db2e'),
            RefCheckpoint(29, 1002, 'c1903360e88a161c56c9034ee75510e7d931ebc7affd922d07f72c0bf7dabb5e'),
            RefCheckpoint(31, 1121, 'e8c9b3f471cd1d17c226179bfd6fd382051ab27541091240ad76c31dfbbc5392'),
            RefCheckpoint(35, 1361, '96c8959f547763e107bc1aa41787a41706e14b4edf1cff99e62d8674445f82cf'),
            RefCheckpoint(40, 1660, 'b0e94b3e2785ffab04bd7b67ce437a38ff7500bb2712f8734b05ea4f07dd40d5'),
            RefCheckpoint(45, 1959, '79b43d5fe06d6620250737c8b7d96628fb6b874a190e585ac0325696c64377d4'),
            RefCheckpoint(50, 2258, 'c6b7f91042bf4d4e1aa5b62fd2775005e2be54809a0ee7795c73ce68cd79fd50'),
            RefCheckpoint(55, 2557, '20b85b8b1a10d13573390b4cbcb7050592ff64abc9c0f44a0b089422ea710aea'),
            RefCheckpoint(63, 3009, '0e98a857e13105b3009cff2b49707e456d8ef7c1c050bb76964de2d281a97c5b'),
            RefCheckpoint(67, 3248, '31364486faa0b0b870bf7740f309345998b6c12b14b8b53f55f17a3e67fb9c57'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='mode05-r11',
        ref_dir='work/astal/m3-final/ref-m05',
        movie='games/astal/movies/boot.txt',
        frames=3154,
        test_writes=_mode_test_writes(5),
        checkpoints=(
            RefCheckpoint(24, 695, 'd260f540f0b1b199ddb2c0339c4d9cdda7e065063b347768e2583b0e286b06a8'),
            RefCheckpoint(26, 813, '1c59f980bcc1db5e8e4873145321d17330b817a231d3682b095477b672547b6a'),
            RefCheckpoint(30, 1054, '807c3340c76f1e4fff0a98af35094b107787846087182894aac5ab779f4140b9'),
            RefCheckpoint(40, 1651, '4887557bf385a6b93f8609a294298ce05faa552e46cb4693fc9149f60a7aabca'),
            RefCheckpoint(50, 2247, '36f0290aadf0f121b1c25cb080204714c5675bc0b7e27bb71502852a8c986b01'),
            RefCheckpoint(60, 2842, '46251d1f7dcba79bfe778a17f664965c7802c02d70fdb4375b9a032a1c72e4b9'),
            RefCheckpoint(65, 3134, '8ec6fe10acaa2f0beb10ed7f5c42e9b98de718ed2512118f9e3e09082a115089'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='ending',
        ref_dir='work/astal/m3-final/ref-end',
        movie='games/astal/movies/boot.txt',
        frames=4068,
        test_writes=_mode_test_writes(5, STAGE_SELECT_POKES + ('060DBCBE:0010',)),
        checkpoints=(
            RefCheckpoint(24, 697, 'd9416a18f0d1247da5a64c4e58b43fdc6a0965d0c1d9016253e12bd5ab2e61c9'),
            RefCheckpoint(26, 817, 'd81fd203179bacc4d6e867c1e69ac8c41428f5188f59a3e0bd2bb69d1e50151b'),
            RefCheckpoint(30, 1056, '5c7344c10cd7b34c5173d85e37b6848e8f9089aa7abc5a5a71724c9ed7e302f6'),
            RefCheckpoint(40, 1655, '63edacc239f1e9f739bafc6dbdfcd42b4dd13bfd9f00ecf93bea4935be15e1f5'),
            RefCheckpoint(50, 2253, 'a8e25299b66dafe24a14745a7a4870b1df4ab936c57724c9659bfdad07f43a99'),
            RefCheckpoint(60, 2851, '853c8c063a26bb16a28456b1349bbd6e35478f1a8d9c6cee454c58e16c86ea51'),
            RefCheckpoint(70, 3449, '604b306270d5468eb4b259143d65b8419cb183dd269c882af2844b1d3978d61e'),
            RefCheckpoint(80, 4048, '94a02173a39cca504aa1e4e8628f0de16cebeb73d131df5082ea7aca489f33d4'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='cpt-r53clear',
        ref_dir='work/astal/m3-final/ref-cpt',
        movie='games/astal/movies/boot.txt',
        frames=4920,
        test_writes=_mode_test_writes(5, STAGE_SELECT_POKES + ('060DBCBE:000E', FORCED_CLEAR_POKE)),
        checkpoints=(
            RefCheckpoint(26, 779, '28b399ced76c4b09a466e9205752bf4e8ae9d508096abb625811a361470899a9'),
            RefCheckpoint(30, 1015, 'f72bd05dff2d76bfb71621856cf0cc1f456daec741fb429037a957fe30c2b48b'),
            RefCheckpoint(35, 1314, '9391b8b36d4ea5f4a48a75d33b13486e1358ecbffc2598eb77164442dff96511'),
            RefCheckpoint(40, 1605, '0fb79dec28c58f9fdfd1d6038ad83e16cc4ef1a8cd1d7d86fdada7a9f492e1c3'),
            RefCheckpoint(50, 2210, '124dbaca992619df00801263a267444458241054374ce39173a20e14c5b67fab'),
            RefCheckpoint(60, 2808, '6ce4be46c994cd93c0113d6b1441fc172671bc92f31feaed0ef0d79ab2c68f02'),
            RefCheckpoint(70, 3405, '6ff0b58454cef4d3cc17c0b5132579fa8dd1d8e9dc364821a1a44b74d1074042'),
            RefCheckpoint(80, 4003, '1430c3b0024b868a59198251d37f6f7c3a2700f627ef15340597dbae9e5ccba1'),
            RefCheckpoint(90, 4600, '78b6b07497801348a188584db7bd895ec6a83ca4e878d68f1759b12115ebf809'),
            RefCheckpoint(95, 4900, '05470664723c04249e10b89ce0a21ecd393db4c563f00a880155430e84689d4c'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r11-late',
        ref_dir='work/astal/m3-final/ref-r11-long',
        movie='games/astal/movies/boot.txt',
        frames=3174,
        test_writes=_stage_test_writes(1, 1),
        checkpoints=(
            RefCheckpoint(30, 1055, 'f8d9fe6d6c1d8590a8e8984cdbc8d27c80e285eb68081aee989ac2e13c847058'),
            RefCheckpoint(35, 1350, '48eb558837a1f848638640036e656e63d1f46d395d4819669e918e4292417bba'),
            RefCheckpoint(40, 1653, 'a4364b63cdd5c7b8cf3e3aab73278c3bece8644145a783b56cf90675ffc5bc24'),
            RefCheckpoint(45, 1956, '7118cc3f2a72ddb0a255198b40c8510964f22bb00cb0d1ccac7682fd969af177'),
            RefCheckpoint(50, 2253, '4f06ef060b8cc90041ecac7f4a5c4c8c5aeebc7ed79f85378f6d4f183e86dac5'),
            RefCheckpoint(55, 2553, 'a8e1c86ec7c578c628a9b997daafab6cd4c0a7c0c7afed663c9287f5f1545143'),
            RefCheckpoint(60, 2854, '8f62eb038253e9ae4a05f02f5025c7fa928e2baa9177ec58267e6dfc3f12ec6d'),
            RefCheckpoint(65, 3154, '7343f2ffd40aa63de17ba194e3091861fc985e722329824c96d609973eddb13b'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
    ),
    RefStageCase(
        name='r64-late',
        ref_dir='work/astal/m3-final/ref-r64-long',
        movie='games/astal/movies/boot.txt',
        frames=2284,
        test_writes=_stage_test_writes(6, 4),
        checkpoints=(
            RefCheckpoint(30, 1070, '104809ec3ba9661f6abcb4215bbf6796c7ee9b746a6409db25c56dfcdc509063'),
            RefCheckpoint(35, 1369, 'a81d9c61e8888ec40f0c6a88f1d985749cb4c5cfd089a618a79d3b89e48c468b'),
            RefCheckpoint(40, 1667, '256424583d01f4d9d80a13bb75e5b32e279a7e47f16a7e7121517321a51a3072'),
            RefCheckpoint(45, 1966, 'b05a7f522df47f067d72c6e84f77e793471cd4a1783d50fd4a11207abb140394'),
            RefCheckpoint(50, 2264, '332a9bed4ca691422f3b92f94d165d682542dc052840eada53867305280c76ca'),
        ),
        max_mad=0.0,
        min_pct_exact=100.0,
        min_pct_within_8=100.0,
        suite='scenes',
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
    if suite == 'extended':
        return [c for c in CASES if c.suite in ('core', 'extended')]
    if suite == 'scenes':
        return [c for c in CASES if c.suite == 'scenes']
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
    parser.add_argument('--suite', choices=('core', 'extended', 'scenes', 'all'), default='core')
    parser.add_argument('--case', action='append', default=[], dest='cases')
    parser.add_argument('--jobs', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=900)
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
