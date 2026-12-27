"""Bami: Gabriel's additions on top of Titan OS (by Victor Ukachukwu, AGPL-3.0).

Kept in this package so upstream Titan changes merge cleanly. The core files only call in here through small,
guarded hooks (context.build, briefing.facts, server._speaker): if this package fails, Titan behaves as stock.
"""
