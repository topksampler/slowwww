"""Every agent is one small file with one job. Add a file here and list it: nothing else has to change."""
from .voice_level import VoiceLevel; from .voice_edges import VoiceEdges; from .voice_ride import VoiceRide; from .voice_tone import VoiceTone
from .voice_dynamics import VoiceDynamics; from .voice_bus import VoiceBus
from .music_balance import MusicBalance; from .music_form import MusicForm; from .music_level import MusicLevel; from .duck import Duck; from .carve import Carve
from .pen_spot import PenSpot; from .pen_place import PenPlace; from .pen_level import PenLevel; from .pen_bus import PenBus
from .note_spot import NoteSpot; from .note_time import NoteTime; from .note_place import NotePlace; from .note_level import NoteLevel; from .fx_bus import FxBus
from .space import Space; from .master import Master; from .orch_seat import OrchSeat; from .music_even import MusicEven; from .music_peaks import MusicPeaks
from .word_sync import WordSync; from .point import Point
ALL = [WordSync(), Point(),
       VoiceLevel(), VoiceEdges(), VoiceRide(), VoiceTone(), VoiceDynamics(), VoiceBus(),
       MusicBalance(), OrchSeat(), MusicEven(), MusicForm(), MusicLevel(), Duck(), Carve(), MusicPeaks(),
       PenSpot(), PenPlace(), PenLevel(), PenBus(),
       NoteSpot(), NoteTime(), NotePlace(), NoteLevel(), FxBus(),
       Space(), Master()]
