"""
State Machine for Code Documentation Generator
States: IDLE → PARSING → ANALYZING → GENERATING → DONE | ERROR
"""

from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List


class State(str, Enum):
    IDLE       = "IDLE"
    PARSING    = "PARSING"
    ANALYZING  = "ANALYZING"
    GENERATING = "GENERATING"
    DONE       = "DONE"
    ERROR      = "ERROR"


class Event(str, Enum):
    START          = "START"
    PARSE_COMPLETE = "PARSE_COMPLETE"
    ANALYZE_DONE   = "ANALYZE_DONE"
    GENERATE_DONE  = "GENERATE_DONE"
    RESET          = "RESET"
    ERROR_OCCURRED = "ERROR_OCCURRED"


# Allowed transitions: (current_state, event) -> next_state
TRANSITIONS = {
    (State.IDLE,       Event.START):          State.PARSING,
    (State.PARSING,    Event.PARSE_COMPLETE):  State.ANALYZING,
    (State.PARSING,    Event.ERROR_OCCURRED):  State.ERROR,
    (State.ANALYZING,  Event.ANALYZE_DONE):    State.GENERATING,
    (State.ANALYZING,  Event.ERROR_OCCURRED):  State.ERROR,
    (State.GENERATING, Event.GENERATE_DONE):   State.DONE,
    (State.GENERATING, Event.ERROR_OCCURRED):  State.ERROR,
    (State.GENERATING, Event.RESET):           State.IDLE,
    (State.DONE,       Event.RESET):           State.IDLE,
    (State.ERROR,      Event.RESET):           State.IDLE,
}


@dataclass
class Transition:
    previous_state: State
    event: Event
    next_state: State
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    note: str = ""


class StateMachine:
    def __init__(self):
        self.current_state: State = State.IDLE
        self.history: List[Transition] = []

    def trigger(self, event: Event, note: str = "") -> State:
        key = (self.current_state, event)
        if key not in TRANSITIONS:
            raise ValueError(
                f"Invalid transition: {self.current_state} + {event}"
            )
        prev = self.current_state
        self.current_state = TRANSITIONS[key]
        self.history.append(Transition(
            previous_state=prev,
            event=event,
            next_state=self.current_state,
            note=note,
        ))
        return self.current_state

    def reset(self):
        self.trigger(Event.RESET, note="Manual reset")

    def to_dict(self) -> dict:
        return {
            "current_state": self.current_state.value,
            "history": [
                {
                    "previous_state": t.previous_state.value,
                    "event": t.event.value,
                    "next_state": t.next_state.value,
                    "timestamp": t.timestamp,
                    "note": t.note,
                }
                for t in self.history
            ],
        }
