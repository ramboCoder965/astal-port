#!/usr/bin/env python3
"""Safeguarded headless/muted Mednafen Saturn reference capture helper."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time


ALLOWED_CODECS = ('cscd', 'png')
ASTAL_3S_MEDNAFEN_ID = '5244769a766dc6904d11d897c87cf049'


def parse_poke(text):
    """Parse ADDR:VALUE (hex high-work-RAM word address, 16-bit hex value) into normalized strings."""
    try:
        addr_s, val_s = text.split(':')
        addr = int(addr_s, 16)
        val = int(val_s, 16)
    except ValueError as exc:
        raise ValueError(f'Invalid poke {text!r}; expected ADDR:VALUE in hex') from exc
    if not (0x06000000 <= addr <= 0x060FFFFE) or addr & 1 or not (0 <= val <= 0xFFFF):
        raise ValueError(f'Invalid poke {text!r}; need an even high-work-RAM word address and a 16-bit value')
    return f'{addr:08x}', f'{val:04x}'


def build_jump_cheats(mode=None, round_num=None, stage_num=None, pokes=()):
    """Build Mednafen ss.cht text for a hands-free post-boot jump via A0SYS kMode02OpeningIntro.

    pokes are extra constant (every-frame) 16-bit big-endian RAM writes given as ADDR:VALUE strings.
    """
    if mode is None and (round_num is not None or stage_num is not None):
        mode = 6
    if mode is None and not pokes:
        return None
    if mode is None:
        lines = [f'[{ASTAL_3S_MEDNAFEN_ID}]']
        for text in pokes:
            addr, val = parse_poke(text)
            lines.append(f'R A 2 B 0 {addr} {val} Poke {addr}')
            lines.append('')
        return '\n'.join(lines) + '\n'

    if not (0 <= int(mode) <= 9):
        raise ValueError(f'Invalid Astal mode {mode!r}; expected 0..9')
    entries = [
        ('060b028a', '0009', 'Skip APT call'),
        ('060b028e', '0009', 'Fallthrough to APT exit'),
        ('060b02a8', f'e2{int(mode):02x}', f'Exit APT into mode {int(mode):02d}'),
    ]
    if round_num is not None:
        entries.append(('060dbb8a', f'{int(round_num) & 0xFFFF:04x}', f'Round {int(round_num)}'))
    if stage_num is not None:
        entries.append(('060dbb8c', f'{int(stage_num) & 0xFFFF:04x}', f'Stage {int(stage_num)}'))
    for text in pokes:
        addr, val = parse_poke(text)
        entries.append((addr, val, f'Poke {addr}'))
    lines = [f'[{ASTAL_3S_MEDNAFEN_ID}]']
    for addr, val, label in entries:
        lines.append(f'R A 2 B 0 {addr} {val} {label}')
        lines.append('')
    return '\n'.join(lines) + '\n'


def check_disk_space(path, min_free_mb):
    """Ensure at least min_free_mb MiB of disk space is available."""
    target = Path(path)
    probe = target if target.exists() else target.parent
    while not probe.exists() and probe != probe.parent:
        probe = probe.parent
    free_bytes = shutil.disk_usage(probe).free
    min_bytes = int(min_free_mb) * 1024 * 1024
    if free_bytes < min_bytes:
        raise RuntimeError(
            f'Insufficient free disk space at {probe}: '
            f'{free_bytes / (1024 * 1024):.1f} MiB < {min_free_mb} MiB'
        )
    return free_bytes


def build_command(mednafen_bin, disc_path, bios_path, out_dir, codec='cscd'):
    """Build a headless, muted Mednafen command with lossless compressed video."""
    if codec not in ALLOWED_CODECS:
        raise ValueError(f'Unsupported or unsafe video codec {codec!r}; allowed: {ALLOWED_CODECS}')
    out = Path(out_dir).resolve()
    return [
        str(Path(mednafen_bin).resolve()),
        '-force_module', 'ss',
        '-ss.bios_na_eu', str(Path(bios_path).resolve()),
        '-ss.h_overscan', '0',
        '-ss.correct_aspect', '0',
        '-ss.slstart', '8',
        '-ss.slend', '231',
        '-video.driver', 'softfb',
        '-sound', '1',
        '-sound.driver', 'sdl',
        '-sound.rate', '44100',
        '-sound.volume', '0',
        '-soundrecord', str(out / 'audio.wav'),
        '-qtrecord', str(out / 'video.mov'),
        '-qtrecord.vcodec', codec,
        '-qtrecord.w_double_threshold', '0',
        '-qtrecord.h_double_threshold', '0',
        str(Path(disc_path).resolve()),
    ]


def should_stop(elapsed_s, total_bytes, free_bytes, max_seconds, max_bytes, min_free_bytes):
    """Return stop reason string if any safeguard limit is reached, else None."""
    if elapsed_s >= max_seconds:
        return 'timeout'
    if total_bytes >= max_bytes:
        return 'size_cap'
    if free_bytes < min_free_bytes:
        return 'disk_floor'
    return None


def file_size(path):
    try:
        return path.stat().st_size
    except FileNotFoundError:
        return 0


def build_crop_scale_filter(width, height):
    """Return an ffmpeg crop+scale filter for pillarboxed 2x2 Saturn captures, or None if already 320x224."""
    if not width or not height or (width == 320 and height == 224):
        return None
    if width == 682 and height == 448:
        return 'crop=640:448:22:0,scale=320:224:flags=neighbor'
    if width == 704 and height == 448:
        return 'crop=640:448:32:0,scale=320:224:flags=neighbor'
    return 'scale=320:224:flags=neighbor'


def run_capture(args):
    out_dir = Path(args.out).resolve()
    check_disk_space(out_dir, args.min_free_mb)
    out_dir.mkdir(parents=True, exist_ok=True)
    mednafen_home = out_dir / 'mednafen-home'
    frames_dir = out_dir / 'frames'
    mednafen_home.mkdir(exist_ok=True)
    frames_dir.mkdir(exist_ok=True)

    cht_text = build_jump_cheats(
        mode=getattr(args, 'jump_mode', None),
        round_num=getattr(args, 'jump_round', None),
        stage_num=getattr(args, 'jump_stage', None),
        pokes=tuple(getattr(args, 'poke', None) or ()),
    )
    if cht_text is not None:
        cht_dir = mednafen_home / 'cheats'
        cht_dir.mkdir(exist_ok=True)
        (cht_dir / 'ss.cht').write_text(cht_text)

    mov_path = out_dir / 'video.mov'
    wav_path = out_dir / 'audio.wav'
    for old in (mov_path, wav_path):
        if old.exists():
            old.unlink()

    cmd = build_command(args.mednafen, args.disc, args.bios, out_dir, codec=args.codec)
    env = dict(os.environ)
    env.update(
        MEDNAFEN_HOME=str(mednafen_home),
        SDL_VIDEODRIVER='dummy',
        SDL_AUDIODRIVER='dummy',
    )
    extra_lib = f'{Path(args.mednafen).resolve().parent.parent}/lib'
    lib_paths = [f'{extra_lib}/x86_64-linux-gnu', extra_lib]
    if env.get('LD_LIBRARY_PATH'):
        lib_paths.append(env['LD_LIBRARY_PATH'])
    env['LD_LIBRARY_PATH'] = ':'.join(lib_paths)

    max_bytes = int(args.max_mb) * 1024 * 1024
    min_free_bytes = int(args.min_free_mb) * 1024 * 1024
    peak_mov = 0
    peak_wav = 0
    stop_reason = 'exited'

    start = time.monotonic()
    with (out_dir / 'run.log').open('w') as logf:
        proc = subprocess.Popen(cmd, env=env, stdout=logf, stderr=subprocess.STDOUT)
        try:
            while proc.poll() is None:
                mov_sz = file_size(mov_path)
                wav_sz = file_size(wav_path)
                peak_mov = max(peak_mov, mov_sz)
                peak_wav = max(peak_wav, wav_sz)
                free_b = shutil.disk_usage(out_dir).free
                reason = should_stop(
                    time.monotonic() - start, mov_sz + wav_sz, free_b,
                    args.seconds, max_bytes, min_free_bytes
                )
                if reason:
                    stop_reason = reason
                    proc.send_signal(signal.SIGINT)
                    try:
                        proc.wait(timeout=3.0)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=3.0)
                    break
                time.sleep(0.2)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()

    peak_mov = max(peak_mov, file_size(mov_path))
    peak_wav = max(peak_wav, file_size(wav_path))

    probe_info = {}
    if mov_path.exists() and mov_path.stat().st_size > 0:
        probe = subprocess.run(
            ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
             '-show_entries', 'stream=codec_name,width,height,nb_frames',
             '-of', 'json', str(mov_path)],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True
        )
        streams = json.loads(probe.stdout).get('streams', [])
        if streams:
            probe_info = streams[0]

        w = int(probe_info.get('width', 0) or 0)
        h = int(probe_info.get('height', 0) or 0)
        vf = f'fps={args.fps}'
        crop_scale = build_crop_scale_filter(w, h)
        if crop_scale:
            vf += f',{crop_scale}'
        subprocess.run(
            ['ffmpeg', '-y', '-v', 'error', '-i', str(mov_path), '-vf', vf,
             str(frames_dir / 'sec-%03d.png')],
            check=True
        )
        if not args.keep_mov:
            mov_path.unlink()

    extracted = sorted(p.name for p in frames_dir.glob('sec-*.png'))
    summary = {
        'codec': args.codec,
        'stop_reason': stop_reason,
        'elapsed_s': round(time.monotonic() - start, 2),
        'peak_mov_bytes': peak_mov,
        'peak_wav_bytes': peak_wav,
        'video_stream': probe_info,
        'extracted_frames': len(extracted),
        'mov_deleted': (not mov_path.exists()),
    }
    (out_dir / 'capture.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2))
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--disc', type=Path, required=True)
    parser.add_argument('--bios', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--mednafen', type=Path,
                        default=Path('work/deps/mednafen/usr/games/mednafen'))
    parser.add_argument('--codec', default='cscd', choices=ALLOWED_CODECS)
    parser.add_argument('--seconds', type=float, default=20.0)
    parser.add_argument('--max-mb', type=int, default=128)
    parser.add_argument('--min-free-mb', type=int, default=2048)
    parser.add_argument('--fps', type=float, default=1.0)
    parser.add_argument('--keep-mov', action='store_true')
    parser.add_argument('--jump-mode', type=int, default=None,
                        help='Optional hands-free post-boot jump mode (0..9; defaults to 6 if round/stage set)')
    parser.add_argument('--jump-round', type=int, default=None,
                        help='Optional hands-free mode-06 round number (060dbb8a)')
    parser.add_argument('--jump-stage', type=int, default=None,
                        help='Optional hands-free mode-06 stage number (060dbb8c)')
    parser.add_argument('--poke', action='append', default=[], metavar='ADDR:VALUE',
                        help='Extra constant big-endian 16-bit RAM cheat (hex word address and value); repeatable')
    args = parser.parse_args(argv)
    run_capture(args)
    return 0


if __name__ == '__main__':
    sys.exit(main())
