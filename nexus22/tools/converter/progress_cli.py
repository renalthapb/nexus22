"""Run the Docling CLI while exposing its structured progress events.

Nexus22 starts Docling as a subprocess and reads its output through pipes. In
that situation the Docling CLI prints its progress bars only once, at the end,
because ``stderr`` is not a terminal. This shim forwards every progress event
from Docling's own ``ProgressPrinter`` as a small JSON line instead, so the
parent process can show real page or phase progress while the conversion runs.

Only the progress printer is replaced; the conversion itself is still the
regular Docling CLI with the original arguments.
"""
import json
import sys

MARKER = '@@nexus22-progress@@'


class _TerminalStream:
    """Make a pipe look like a terminal for Docling's fallback printer."""

    def __init__(self, stream):
        self._stream = stream

    def write(self, text):
        return self._stream.write(text)

    def flush(self):
        return self._stream.flush()

    def isatty(self):
        return True

    def __getattr__(self, name):
        return getattr(self._stream, name)


def _value(value):
    return getattr(value, 'value', value)


def _event_payload(event):
    kind = _value(getattr(event, 'kind', event.__class__.__name__))
    payload = {'event': kind}
    for field in ('document_index', 'document_name', 'page_no', 'success',
                  'completed_pages', 'total_pages', 'step', 'label',
                  'completed_items', 'total_items', 'phase', 'status'):
        value = getattr(event, field, None)
        if value is not None:
            payload[field] = _value(value)
    return payload


def _install_printer():
    """Replace Docling's progress printer with a JSON line writer.

    Returns ``True`` when the patch was applied. Older or future Docling
    versions may change this class; in that case the caller falls back to the
    terminal shim below.
    """
    from docling.utils.progress import ProgressPrinter

    if getattr(ProgressPrinter, '_nexus22_json', False):
        return True

    def __call__(self, event):
        with self._lock:
            try:
                stream = self.stream or sys.stderr
                stream.write(MARKER + ' ' + json.dumps(_event_payload(event)) + '\n')
                stream.flush()
            except Exception:
                # A broken progress line must never break the conversion.
                pass

    ProgressPrinter.__call__ = __call__
    ProgressPrinter._nexus22_json = True
    return True


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print('Usage: progress_cli.py <docling arguments>', file=sys.stderr)
        return 2
    try:
        _install_printer()
    except Exception:
        # Fall back to the old terminal shim so a Docling update that renames
        # the printer still yields progress bars when possible.
        sys.stderr = _TerminalStream(sys.stderr)
    sys.argv = ['docling', *argv]
    from docling.cli.main import app
    app()
    return 0


if __name__ == '__main__':
    sys.exit(main())
