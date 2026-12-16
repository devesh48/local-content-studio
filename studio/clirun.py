"""Safeguarded execution of user-edited ffmpeg CLI commands.

The dashboard's CLI drawer is prefilled with the exact preview command(s)
from clip.preview_commands(); Lord may edit them and run them against the
real ffmpeg.  This module is the only place those strings are executed.

Safety shape (no shell, ever):
  * Commands are split on blank lines / lines starting with ``ffmpeg``;
    backslash line-continuations are joined.  1-4 commands per run,
    executed sequentially in one job / one output/cli-<timestamp>/ folder.
  * Each command is scanned for shell metacharacters outside quotes
    (; & | > < ` $( ${) and parsed with shlex (PowerShell-style double
    quotes; Windows backslash paths outside quotes become forward slashes).
  * argv[0] must be exactly ``ffmpeg`` / ``ffmpeg.exe`` (no path); the
    binary actually executed is the ffmpeg found on PATH.
  * Every -i input must resolve under studio input/ (input/.thumbs/...
    included) and exist -- except the generated overlay PNGs the preview
    names (output/_overlay*.png), which are allowed only if they exist;
    if missing, the error says to render via Manual or remove the overlay.
    The only lavfi input allowed is the generated anullsrc pattern
    (``-f lavfi ... -i anullsrc=...``).
  * Every output positional must be under output/ with an allowed media
    extension; its basename is rewritten into output/cli-<timestamp>/
    so the gallery/queue pick it up.  Absolute paths, ``..`` traversal,
    protocols (://, pipe:, concat:, ...), file-reading flags/filters
    (-filter_script, -/option, movie=/subtitles=/fontfile=, ...) and
    unknown flags are rejected synchronously with a clear 400 message.
  * Execution is subprocess with a list argv, shell=False, stdin closed,
    cwd = studio folder, stderr streamed into the job log (progress
    ``time=`` lines throttled to ~1/sec), 30-minute total timeout, kill
    on timeout.  -y is ensured; -v error / -nostats from the preview are
    normalised to -v info / -stats so progress actually streams (the
    adjustment is logged, and the exact executed command is logged).
"""
import codecs
import queue
import re
import shlex
import shutil
import subprocess
import threading
import time
from pathlib import Path

from .util import BASE, INPUT_DIR, OUTPUT_DIR

MAX_COMMAND_CHARS = 20_000
MAX_COMMANDS = 4
TIMEOUT_SECONDS = 30 * 60
OUTPUT_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v",
               ".mp3", ".wav", ".gif", ".jpg", ".png"}

# ------------------------------------------------------------------ flag sets
# Classification matters: an option we think takes a value but ffmpeg
# treats as boolean would let the following output hide from validation.
# So the boolean set is only flags that are certainly boolean in ffmpeg,
# the value set is common render options, and anything unknown is
# rejected rather than guessed.
_BOOLEAN_FLAGS = {
    "y", "n", "nostdin", "hide_banner", "stats", "nostats",
    "benchmark", "benchmark_all", "re", "accurate_seek", "noaccurate_seek",
    "seek_timestamp", "shortest", "an", "vn", "sn", "dn",
    "copyinkf", "copyts", "start_at_zero", "bitexact",
    "ignore_unknown", "autorotate", "noautorotate", "debug_ts",
}
_VALUE_FLAGS = {
    # global / logging / hardware
    "v", "loglevel", "timelimit", "max_alloc", "cpuflags", "cpucount",
    "filter_threads", "filter_complex_threads", "stats_period",
    "init_hw_device", "filter_hw_device", "hwaccel", "hwaccel_device",
    "hwaccel_output_format", "hwaccel_flags", "vaapi_device", "qsv_device",
    "d3d11va_device", "cuda_device", "vulkan_device", "opencl_device",
    "debug", "vismv", "sws_flags", "fflags", "flags", "flags2",
    "mpv_flags", "idct", "ec", "error_resilience", "bug", "strict",
    "lowres", "skip_frame", "skip_idct", "skip_loop_filter",
    "export_side_data", "display_rotation", "readrate",
    "readrate_initial_burst", "max_muxing_queue_size",
    "muxing_queue_data_threshold",
    # input
    "i", "f", "ss", "to", "t", "itsoffset", "stream_loop", "loop",
    "framerate", "video_size", "pixel_format", "input_format",
    "thread_queue_size", "probesize", "analyzeduration", "fpsprobesize",
    "format_probesize", "rw_timeout", "timeout", "input_ts_offset",
    # mapping / metadata
    "map", "map_channel", "map_metadata", "map_chapters", "metadata",
    "disposition", "tag", "language", "programid", "streamid",
    # filters
    "vf", "af", "filter", "filter_complex",
    # codecs / encoding (generic + x264/x265/nvenc/qsv/amf style AVOptions;
    # codec boolean AVOptions take an explicit 1/0 value in ffmpeg)
    "c", "codec", "acodec", "vcodec", "scodec", "dcodec", "bsf",
    "b", "ab", "vb", "maxrate", "minrate", "bufsize", "rc_init_occupancy",
    "crf", "cq", "qp", "q", "qscale", "qmin", "qmax", "qdiff", "qblur",
    "qcomp", "i_qfactor", "b_qfactor", "chromaoffset", "preset", "tune",
    "profile", "level", "tier", "pix_fmt", "sample_fmt", "r", "fpsmax",
    "s", "aspect", "ar", "ac", "channels", "channel_layout", "vol",
    "aframes", "vframes", "frames", "dframes", "g", "keyint_min",
    "keyint", "sc_threshold", "scenecut", "bf", "bframes", "b_strategy",
    "refs", "threads", "x264-params", "x265-params", "svtav1-params",
    "aom-params", "forced_key_frames", "force_key_frames", "rc",
    "rc_lookahead", "lookahead", "lookahead_level", "spatial_aq",
    "temporal_aq", "aq_mode", "aq_strength", "weightb", "weightp",
    "mbtree", "direct_pred", "b_adapt", "b_pyramid", "cabac", "deblock",
    "psy", "psy_rd", "partitions", "me", "me_method", "subme", "merange",
    "me_range", "trellis", "fast_pskip", "aud", "nal_hrd", "filler",
    "pic_struct", "constrained_encoding", "strict_gop", "b_ref_mode",
    "multipass", "surfaces", "delay", "zerolatency", "gop", "cqp",
    "bitrate", "intra_refresh", "cmp", "subcmp", "mbcmp", "precmp",
    "dia_size", "pre_dia_size", "subq", "coder", "context", "sc_factor",
    "lmin", "lmax", "nssew", "skip_threshold", "skip_factor", "skip_exp",
    "mpeg_quant", "qns", "global_quality", "compression_level",
    "canvas_size", "target", "standard", "tv_standard",
    # audio encoding
    "aac_coder", "cutoff", "application", "frame_duration", "vbr",
    "packet_loss", "fec", "dtx", "bitrate_mode", "aac_ms", "aac_is",
    "aac_pns", "aac_tns", "aac_ltp", "aac_pred", "mid_side",
    "intensity_stereo", "ms", "drc_scale", "downmix", "center_mixlev",
    "surround_mixlev", "lfe_mix_level", "rematrix_volume",
    "rematrix_maxval", "sample_rate", "audio_service_type",
    # colour / frame properties
    "color_primaries", "color_trc", "colorspace", "color_range",
    "chroma_sample_location", "field_order", "top", "field",
    # muxing / timing / sync
    "movflags", "moov_size", "frag_duration", "frag_size",
    "frag_interleave", "min_frag_duration", "brand", "use_editlist",
    "movie_timescale", "video_track_timescale", "enc_time_base",
    "time_base", "muxdelay", "muxpreload", "muxrate", "start_time",
    "recording_time", "fs", "timestamp", "vsync", "async", "fps_mode",
    "avoid_negative_ts", "output_ts_offset", "ts_offset",
    "shortest_buf_duration", "pmt_pid", "pcr_period", "pat_period",
    "sdt_period", "pes_payload_size", "service_id", "service_name",
    "service_provider", "mpegts_flags", "mpegts_service_type",
    "mpegts_pmt_start_pid", "mpegts_start_pid", "mpegts_m2ts_mode",
}
# Flags that read/write files, open servers, or are not render commands.
_DANGEROUS_FLAGS = {
    "filter_script", "filter_complex_script", "lavfi", "graph",
    "dump_attachment", "attach", "progress", "report", "stdin",
    "pass", "passlogfile", "vstats", "vstats_file", "stats_file",
    "protocol_whitelist", "protocol_blacklist", "whitelist", "blacklist",
    "format_opts", "codec_opts", "cryptokey", "decryption_key",
    "encryption_key", "encryption_iv", "listen", "multiple_requests",
    "h", "help", "version", "buildconf", "formats", "codecs", "encoders",
    "decoders", "filters", "pix_fmts", "layouts", "sample_fmts",
    "protocols", "devices", "hwaccels", "sources", "sinks",
}
_FILTER_FLAGS = {"vf", "af", "filter", "filter_complex"}
# Input/output formats that smuggle in other files or streams.
_BAD_FORMATS = {
    "pipe", "concat", "tee", "segment", "hls", "dash", "data", "null",
    "rtsp", "rtp", "tcp", "udp", "http", "https", "ftp", "srt", "rist",
    "image2pipe", "stream_segment", "ssegment", "mpjpeg", "multipart",
}
# Filter-graph constructs that read files from disk.
_BAD_FILTER = re.compile(
    r"(?<![A-Za-z0-9_])(movie|amovie|subtitles|ass|sendcmd|zmq|lut3d|"
    r"haldclut|haldclutsrc|colorchart)\s*=|"
    r"(?<![A-Za-z0-9_])(fontfile|textfile|filename|file)\s*=",
    re.IGNORECASE)
_PROTOCOL = re.compile(
    r"://|(?<![A-Za-z0-9_])(pipe|concat|tcp|udp|rtp|rtsp|http|https|ftp|"
    r"file|data|crypto|fd|subfile|cache|async|lavfi|rtmp|rtmps|srt|rist):",
    re.IGNORECASE)
_DRIVE = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]")
_ANULLSRC = re.compile(r"^anullsrc(=[A-Za-z0-9_=:.,+\-]*)?$", re.IGNORECASE)
_FFMPEG_LINE = re.compile(r"ffmpeg(\.exe)?(\s|$)", re.IGNORECASE)
_FLAG_NAME = re.compile(r"^[A-Za-z0-9_\-]+(:[A-Za-z0-9_\[\]]+)*$")


class _CliError(RuntimeError):
    """Runtime failure that still has a job folder worth showing."""

    def __init__(self, message, job_dir=None):
        super().__init__(message)
        self.job_dir = job_dir


# ------------------------------------------------------------------- splitting
def _split_commands(text):
    """Split pasted text into one raw string per ffmpeg command.

    Separators: blank lines and lines starting with ``ffmpeg`` (the
    two-format preview).  Inside a command, lines must be joined with a
    trailing backslash continuation -- a bare newline inside a command
    is rejected, as is a full-line ``#`` comment only when it stands
    between commands.
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError('Send {"command": "ffmpeg ..."} with a non-empty command.')
    if len(text) > MAX_COMMAND_CHARS:
        raise ValueError(f"Command too long (over {MAX_COMMAND_CHARS} characters).")
    if "\x00" in text:
        raise ValueError("Command contains a NUL byte.")
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    chunks, cur = [], []

    def flush():
        nonlocal cur
        if any(line.strip() for line in cur):
            chunks.append(cur)
        cur = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            flush()
            continue
        if not cur and stripped.startswith("#"):
            continue  # comment between commands
        if cur and _FFMPEG_LINE.match(stripped) \
                and not cur[-1].rstrip().endswith("\\"):
            flush()
        cur.append(line)
    flush()
    if not chunks:
        raise ValueError("No ffmpeg command found.")
    if len(chunks) > MAX_COMMANDS:
        raise ValueError(
            f"Too many commands ({len(chunks)}); run at most {MAX_COMMANDS} "
            "ffmpeg commands at a time.")
    raw_commands = []
    for chunk in chunks:
        parts = []
        for idx, line in enumerate(chunk):
            if idx < len(chunk) - 1:
                if not line.rstrip().endswith("\\"):
                    raise ValueError(
                        "Newline inside a command: put each ffmpeg command "
                        "on one line, join wrapped lines with a trailing "
                        "backslash (\\), or separate commands with a blank "
                        "line.")
                parts.append(line.rstrip()[:-1])  # drop continuation "\"
            else:
                if line.rstrip().endswith("\\"):
                    raise ValueError(
                        "Command ends with a backslash continuation but "
                        "nothing follows it.")
                parts.append(line)
        raw_commands.append("".join(parts).strip())
    return raw_commands


def _scan_and_prepare(raw):
    """Reject shell metacharacters outside quotes; prepare for shlex.

    Inside single/double quotes, ; & | > < ` $( are literal argument
    text (the preview's filter graph needs its ``;`` separators) and no
    shell ever sees them.  Outside quotes they are rejected outright.
    A ``#`` preceded by whitespace outside quotes starts a comment.
    Windows path backslashes outside quotes (input\\clip.mp4) become
    forward slashes so shlex does not eat them as escapes.
    """
    out, i, in_single, in_double = [], 0, False, False
    while i < len(raw):
        c = raw[i]
        if in_single:
            out.append(c)
            if c == "'":
                in_single = False
            i += 1
            continue
        if in_double:
            out.append(c)
            if c == "\\" and i + 1 < len(raw) and raw[i + 1] in '"\\$`':
                out.append(raw[i + 1])
                i += 2
                continue
            if c == '"':
                in_double = False
            i += 1
            continue
        if c == "'":
            in_single = True
            out.append(c)
        elif c == '"':
            in_double = True
            out.append(c)
        elif c == "#" and (i == 0 or raw[i - 1] in " \t"):
            break  # trailing comment
        elif c in ";&|><`":
            raise ValueError(
                f"Shell character {c!r} outside quotes is not allowed: "
                "only plain ffmpeg commands run here (no shell, no pipes "
                "or redirects). Quote filter graphs, e.g. "
                '-filter_complex "...;..." as the preview does.')
        elif c == "$" and i + 1 < len(raw) and raw[i + 1] in "({":
            raise ValueError(
                "Shell substitution $(...) / ${...} is not allowed: only "
                "plain ffmpeg commands run here (no shell).")
        elif c == "\\" and i + 1 < len(raw) and raw[i + 1] in "'\"":
            out.append(raw[i:i + 2])  # escaped quote: keep for shlex
            i += 2
            continue
        elif c == "\\":
            prev = raw[i - 1] if i > 0 else ""
            nxt = raw[i + 1] if i + 1 < len(raw) else ""
            if (prev.isalnum() or prev in "._-") \
                    and (nxt.isalnum() or nxt in "._-"):
                out.append("/")  # Windows path separator
            else:
                out.append(c)
        else:
            out.append(c)
        i += 1
    if in_single or in_double:
        raise ValueError("Unmatched quote in command; check the quoting.")
    return "".join(out)


def _check_token_paths(tokens):
    """Reject protocols / absolute paths / traversal in any argument."""
    for tok in tokens[1:]:
        if _PROTOCOL.search(tok):
            raise ValueError(
                f"Protocol in {tok!r} is not allowed: inputs must be "
                "files under input/ and outputs under output/ (no "
                "pipe:, concat:, URLs or other protocols).")
        if _DRIVE.search(tok) or re.match(r"^[A-Za-z]:", tok) \
                or tok.startswith(("/", "\\")) \
                or re.search(r"(?:^|[=:'\",])\\\\", tok) \
                or re.search(r"(?:^|[=:'\",\(])/(?=[A-Za-z0-9_.\-])", tok) \
                or tok == "~" or re.search(r"(?:^|[=:'\",])~[/\\]", tok):
            raise ValueError(
                f"Absolute path in {tok!r} is not allowed: use paths "
                "relative to the studio folder, e.g. input/clip.mp4 and "
                "output/clip-9x16.mp4.")
        if ".." in re.split(r"[/\\]", tok):
            raise ValueError(
                f"Path traversal (..) in {tok!r} is not allowed: inputs "
                "must stay under input/ and outputs under output/.")


def _normalise_rel(value):
    """input\\x.mp4 / ./input//x.mp4 -> input/x.mp4 (prefix lower-cased)."""
    v = value.replace("\\", "/")
    while v.startswith("./"):
        v = v[2:]
    parts = [p for p in v.split("/") if p not in ("", ".")]
    if parts and parts[0].lower() in ("input", "output"):
        parts[0] = parts[0].lower()
    return "/".join(parts)


def _validate_input(value, pending_format):
    """Return the argv value for one -i input, or raise ValueError."""
    if pending_format == "lavfi":
        if _ANULLSRC.match(value):
            return value
        raise ValueError(
            "Only the generated silent-audio lavfi input is allowed "
            f"(-f lavfi -i anullsrc=...), not {value!r}.")
    if value.lower().startswith("anullsrc"):
        raise ValueError(
            "anullsrc needs -f lavfi before it: "
            "-f lavfi -t <seconds> -i anullsrc=r=48000:cl=stereo")
    if value == "-":
        raise ValueError("Reading from stdin (-i -) is not allowed; "
                         "use a file under input/.")
    rel = _normalise_rel(value)
    if rel.startswith("output/"):
        rest = rel[len("output/"):]
        if "/" not in rest and rest.lower().startswith("_overlay") \
                and rest.lower().endswith(".png"):
            if (OUTPUT_DIR / rest).is_file():
                return rel
            raise ValueError(
                f"Overlay image {value} does not exist standalone: it is "
                "generated during a Manual render. Render via Manual "
                "(which creates it), or remove the overlay input and "
                "its overlay filter from the command, then run again.")
        raise ValueError(
            f"Input {value!r} is under output/: CLI inputs must be "
            "under input/ (copy the file there first). Only generated "
            "output/_overlay*.png overlays may be read from output/.")
    if not rel.startswith("input/") or rel == "input":
        raise ValueError(
            f"Input {value!r} must be under input/, e.g. "
            "input/source.mp4 (put the file in the studio input folder).")
    resolved = (BASE / rel).resolve()
    if INPUT_DIR.resolve() not in resolved.parents:
        raise ValueError(f"Input {value!r} escapes the input folder.")
    if not resolved.is_file():
        raise ValueError(
            f"Input file not found: {rel} (put the file in the studio "
            "input folder first).")
    return rel


def _validate_output(value):
    """Return the basename for one output positional, or raise."""
    if value == "-":
        raise ValueError("Writing to stdout (-) is not allowed; use an "
                         "output/... file.")
    rel = _normalise_rel(value)
    if not rel.startswith("output/") or rel == "output":
        raise ValueError(
            f"Output {value!r} must be under output/, e.g. "
            "output/clip-9x16.mp4 (it is placed in a new "
            "output/cli-<timestamp>/ folder).")
    basename = rel.rsplit("/", 1)[-1]
    if not basename or basename.startswith("_overlay"):
        raise ValueError(
            f"Output name {basename!r} is reserved/empty; pick a name "
            "like clip-9x16.mp4.")
    if Path(basename).suffix.lower() not in OUTPUT_EXTS:
        raise ValueError(
            f"Output {value!r} has a disallowed extension; allowed: "
            + ", ".join(sorted(e.lstrip('.') for e in OUTPUT_EXTS)) + ".")
    return basename


def _parse_command(raw):
    """Parse + validate one raw command; return a plan dict (no folder yet).

    The plan carries argv tokens with inputs normalised, output
    positionals marked for basename rewriting, and adjustment notes.
    """
    prepared = _scan_and_prepare(raw)
    try:
        tokens = shlex.split(prepared, posix=True)
    except ValueError as e:
        raise ValueError(f"Could not parse command (check quotes): {e}")
    if not tokens:
        raise ValueError("Empty command.")
    if tokens[0].lower() not in ("ffmpeg", "ffmpeg.exe"):
        raise ValueError(
            f"Only ffmpeg commands can run here; {tokens[0]!r} is not "
            "allowed. Start the command with plain 'ffmpeg' (no path).")
    _check_token_paths(tokens)

    argv = ["ffmpeg"]            # argv[0] replaced with PATH ffmpeg later
    notes, inputs, outputs = [], [], []   # outputs: (argv index, basename)
    pending_format = None        # -f waiting for its -i / output
    seen_y = seen_nostdin = seen_hide_banner = seen_stats = False
    seen_verbosity = False
    i = 1
    while i < len(tokens):
        tok = tokens[i]
        if tok == "--":
            raise ValueError("'--' is not allowed in ffmpeg commands here.")
        if not (tok.startswith("-") and tok != "-"
                and not re.match(r"^-\d", tok)):
            basename = _validate_output(tok)
            if pending_format == "lavfi":
                raise ValueError("-f lavfi is only allowed for the "
                                 "generated anullsrc input, not as an "
                                 "output format.")
            pending_format = None
            outputs.append((len(argv), basename))
            argv.append(tok)     # rewritten once the job folder exists
            i += 1
            continue
        name_full = tok[1:]
        if name_full.startswith("/"):
            raise ValueError(
                f"Flag {tok!r} reads its value from a file (-/option); "
                "that is not allowed. Paste the value inline instead.")
        if "=" in name_full:
            name, inline = name_full.split("=", 1)
        else:
            name, inline = name_full, None
        if not _FLAG_NAME.match(name):
            raise ValueError(f"Invalid flag {tok!r}.")
        base = name.split(":", 1)[0].lower().replace("-", "_")
        if base in _DANGEROUS_FLAGS or base.endswith("_script") \
                or base.endswith(("_filename", "_file", "_path", "_dir",
                                  "_url")) \
                or base.startswith(("hls_", "dash_", "segment_")):
            raise ValueError(
                f"Flag -{name} is not allowed in CLI runs (it reads or "
                "writes files outside the input/output folders, or is "
                "not a render option). Remove it and run again.")
        if base in _BOOLEAN_FLAGS:
            if inline is not None:
                raise ValueError(f"Flag -{name} takes no value.")
            if base == "n":
                notes.append("Replaced -n with -y (CLI runs always "
                             "overwrite their fresh cli folder).")
                tok = "-y"
                seen_y = True
            elif base == "nostats":
                notes.append("Replaced -nostats with -stats so progress "
                             "streams into the log.")
                tok = "-stats"
                seen_stats = True
            elif base == "y":
                seen_y = True
            elif base == "nostdin":
                seen_nostdin = True
            elif base == "hide_banner":
                seen_hide_banner = True
            elif base == "stats":
                seen_stats = True
            argv.append(tok)
            i += 1
            continue
        if base not in _VALUE_FLAGS:
            raise ValueError(
                f"Flag -{name} is not in the allowed set for CLI runs. "
                "Remove it, or use the Manual render for that option.")
        if inline is not None:
            value, step = inline, 1
        else:
            if i + 1 >= len(tokens):
                raise ValueError(f"Flag -{name} is missing its value.")
            value, step = tokens[i + 1], 2
        if base == "f":
            fmt = value.lower()
            if fmt in _BAD_FORMATS:
                raise ValueError(
                    f"Format -f {value} is not allowed in CLI runs (it "
                    "can pull in other files/streams). Use a plain file "
                    "input under input/.")
            pending_format = fmt
            argv.extend([tok] if inline is not None else [tok, value])
        elif base == "i":
            normalised = _validate_input(value, pending_format)
            pending_format = None
            inputs.append(normalised)
            if inline is not None:
                argv.append(f"-{name}={normalised}")
            else:
                argv.extend([tok, normalised])
        elif base in _FILTER_FLAGS:
            if _BAD_FILTER.search(value):
                raise ValueError(
                    "Filter graphs that read files (movie=, subtitles=, "
                    "ass=, lut3d=, fontfile=/textfile=/file=, ...) are "
                    "not allowed in CLI runs. Use an overlay PNG input "
                    "or map a stream from an input/ file instead.")
            argv.extend([tok] if inline is not None else [tok, value])
        elif base in ("v", "loglevel"):
            seen_verbosity = True
            level = value.lower()
            quiet = level in ("quiet", "panic", "fatal", "error",
                              "warning") or any(
                                  part in ("quiet", "panic", "fatal",
                                           "error", "warning")
                                  for part in level.split("+")) or (
                                      level.lstrip("+-").isdigit()
                                      and int(level) < 32)
            if quiet:
                notes.append(f"Changed -{name} {value} to -v info so "
                             "ffmpeg progress streams into the log.")
                argv.extend(["-v", "info"])
            else:
                argv.extend([tok] if inline is not None else [tok, value])
        else:
            argv.extend([tok] if inline is not None else [tok, value])
        i += step
    if pending_format == "lavfi":
        raise ValueError("-f lavfi is only allowed for the generated "
                         "anullsrc input (-f lavfi -i anullsrc=...).")
    if not inputs:
        raise ValueError("Command has no -i input; add e.g. "
                         "-i input/source.mp4.")
    if not outputs:
        raise ValueError("Command has no output file; end it with e.g. "
                         "output/clip-9x16.mp4.")
    # Insert the safeguards the preview may not carry, right after ffmpeg.
    insert = []
    if not seen_y:
        insert.append("-y")
        notes.append("Added -y (overwrite inside the fresh cli folder).")
    if not seen_nostdin:
        insert.append("-nostdin")
    if not seen_hide_banner:
        insert.append("-hide_banner")
    if not seen_verbosity:
        insert.extend(["-v", "info"])
    if not seen_stats:
        insert.append("-stats")
    if insert:
        argv[1:1] = insert
        outputs = [(idx + len(insert), base) for idx, base in outputs]
    return {"argv": argv, "notes": notes, "inputs": inputs,
            "outputs": outputs}


def _quote(arg):
    """Preview-style quoting for the logged command (PowerShell-safe)."""
    arg = str(arg)
    if re.fullmatch(r"[A-Za-z0-9_@%+=:,./\\-]+", arg):
        return arg
    return '"' + arg.replace('"', '\\"') + '"'


def prepare_cli_run(command):
    """Validate synchronously and create output/cli-<timestamp>/.

    Raises ValueError (the handler turns it into a 400) before any job
    starts.  Returns a plan for run_cli_plan().
    """
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise ValueError("ffmpeg not found on PATH. Install ffmpeg first "
                         "(see README).")
    plans = [_parse_command(raw) for raw in _split_commands(command)]
    OUTPUT_DIR.mkdir(exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    folder = OUTPUT_DIR / f"cli-{stamp}"
    counter = 2
    while folder.exists():
        folder = OUTPUT_DIR / f"cli-{stamp}-{counter}"
        counter += 1
    folder.mkdir(parents=True)
    used_names = set()
    for plan in plans:
        plan["argv"][0] = ffmpeg
        out_paths = []
        for idx, basename in plan["outputs"]:
            name = basename
            if name.lower() in used_names:  # keep both renders
                stem, suffix = Path(name).stem, Path(name).suffix
                n = 2
                while f"{stem}-{n}{suffix}".lower() in used_names:
                    n += 1
                name = f"{stem}-{n}{suffix}"
                plan["notes"].append(
                    f"Output {basename} already used in this run; "
                    f"saving this one as {name}.")
            used_names.add(name.lower())
            rel = f"output/{folder.name}/{name}"
            plan["argv"][idx] = rel
            out_paths.append(rel)
        plan["out_paths"] = out_paths
        plan["display"] = " ".join(
            ["ffmpeg"] + [_quote(a) for a in plan["argv"][1:]])
    return {"folder": folder, "commands": plans}


# ------------------------------------------------------------------- execution
def _reader(proc, lines):
    """Split ffmpeg stderr on \\r and \\n (progress uses \\r)."""
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    buf = ""
    try:
        while True:
            chunk = proc.stdout.read1(4096) if hasattr(proc.stdout, "read1") \
                else proc.stdout.read(4096)
            if not chunk:
                break
            buf += decoder.decode(chunk)
            parts = re.split(r"[\r\n]+", buf)
            buf = parts.pop()
            for part in parts:
                lines.put(part)
    except (OSError, ValueError):
        pass
    finally:
        tail = buf + decoder.decode(b"", final=True)
        if tail.strip():
            lines.put(tail)
        lines.put(None)  # EOF sentinel


def _run_one(plan, folder, deadline, log, label):
    log(f"{label}: {plan['display']}")
    for note in plan["notes"]:
        log(f"  note: {note}")
    for rel in plan["out_paths"]:
        log(f"  output: {rel}")
    try:
        proc = subprocess.Popen(
            plan["argv"], cwd=str(BASE), shell=False,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, bufsize=0)
    except OSError as e:
        raise _CliError(f"Could not start ffmpeg: {e}", folder)
    lines = queue.Queue()
    threading.Thread(target=_reader, args=(proc, lines),
                     daemon=True).start()
    tail, logged, truncated = [], 0, False
    last_progress = 0.0
    while True:
        if time.monotonic() > deadline:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            raise _CliError(
                f"ffmpeg timed out after {TIMEOUT_SECONDS // 60} minutes "
                "and was killed. Shorten the clip or lower the quality, "
                "then run again.", folder)
        try:
            line = lines.get(timeout=0.5)
        except queue.Empty:
            if proc.poll() is not None:
                break
            continue
        if line is None:  # EOF
            break
        line = line.strip()
        if not line:
            continue
        tail = (tail + [line])[-30:]
        progress = re.search(r"\btime=(\S+)", line) and (
            "frame=" in line or "size=" in line)
        if progress:
            now = time.monotonic()
            if now - last_progress < 1.0:
                continue  # throttle progress spam
            last_progress = now
            bits = [f"time={re.search(r'time=(\S+)', line).group(1)}"]
            for key in ("frame", "fps", "speed", "bitrate"):
                m = re.search(rf"\b{key}=\s*(\S+)", line)
                if m:
                    bits.append(f"{key}={m.group(1)}")
            log("  progress " + " ".join(bits))
            logged += 1
            continue
        if logged >= 800:
            if not truncated:
                log("  ... log truncated (ffmpeg output too long); "
                    "the final error, if any, is reported below.")
                truncated = True
            continue
        log("  " + line[:2000])
        logged += 1
    returncode = proc.wait()
    if returncode != 0:
        detail = "\n".join(tail[-8:])
        raise _CliError(
            f"ffmpeg failed (exit {returncode}). Last output:\n{detail}",
            folder)
    for rel in plan["out_paths"]:
        name = rel.rsplit("/", 1)[-1]
        if "%" in name:  # image2 pattern: at least one frame must exist
            pattern = re.sub(r"%\d*d", "*", name)
            if not list(folder.glob(pattern)):
                raise _CliError(
                    f"ffmpeg finished but produced no files matching "
                    f"{rel}.", folder)
        elif not (BASE / rel).is_file():
            raise _CliError(
                f"ffmpeg finished but the output {rel} was not created.",
                folder)
    log(f"{label} done: " + ", ".join(plan["out_paths"]))


def run_cli_plan(plan, log=print):
    """Job body for start_job: run the validated commands sequentially."""
    folder = plan["folder"]
    deadline = time.monotonic() + TIMEOUT_SECONDS
    total = len(plan["commands"])
    log(f"CLI run: {total} command(s) into output/{folder.name}/")
    for idx, cmd in enumerate(plan["commands"], 1):
        _run_one(cmd, folder, deadline, log,
                 f"Command {idx}/{total}")
    log(f"Done: output/{folder.name}/")
    return folder
