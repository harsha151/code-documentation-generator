"""
Schemas for Code Documentation Generator
Uses stdlib dataclasses (no pydantic required).
"""

from dataclasses import dataclass, field, asdict
from typing import List, Optional, Any
import json


# ─── Code Parser Tool ────────────────────────────────────────────

@dataclass
class ParseCodeInput:
    code: str
    language: str = "python"
    filename: str = "unknown"


@dataclass
class ParameterInfo:
    name: str
    type_hint: Optional[str] = None
    default: Optional[str] = None
    description: str = ""


@dataclass
class FunctionInfo:
    name: str
    parameters: List["ParameterInfo"] = field(default_factory=list)
    return_type: Optional[str] = None
    docstring: Optional[str] = None
    decorators: List[str] = field(default_factory=list)
    is_async: bool = False
    line_number: int = 0
    complexity: int = 1

    @classmethod
    def from_dict(cls, d: dict) -> "FunctionInfo":
        params = [ParameterInfo(**p) if isinstance(p, dict) else p
                  for p in d.get("parameters", [])]
        return cls(
            name=d.get("name", ""),
            parameters=params,
            return_type=d.get("return_type"),
            docstring=d.get("docstring"),
            decorators=d.get("decorators", []),
            is_async=d.get("is_async", False),
            line_number=d.get("line_number", 0),
            complexity=d.get("complexity", 1),
        )


@dataclass
class ClassInfo:
    name: str
    bases: List[str] = field(default_factory=list)
    docstring: Optional[str] = None
    methods: List[FunctionInfo] = field(default_factory=list)
    attributes: List[str] = field(default_factory=list)
    line_number: int = 0

    @classmethod
    def from_dict(cls, d: dict) -> "ClassInfo":
        methods = [FunctionInfo.from_dict(m) if isinstance(m, dict) else m
                   for m in d.get("methods", [])]
        return cls(
            name=d.get("name", ""),
            bases=d.get("bases", []),
            docstring=d.get("docstring"),
            methods=methods,
            attributes=d.get("attributes", []),
            line_number=d.get("line_number", 0),
        )


@dataclass
class ParseCodeOutput:
    language: str = ""
    filename: str = ""
    functions: List[FunctionInfo] = field(default_factory=list)
    classes: List[ClassInfo] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    module_docstring: Optional[str] = None
    total_lines: int = 0
    parse_success: bool = True
    error_message: Optional[str] = None

    def model_dump(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "ParseCodeOutput":
        functions = [FunctionInfo.from_dict(f) if isinstance(f, dict) else f
                     for f in d.get("functions", [])]
        classes = [ClassInfo.from_dict(c) if isinstance(c, dict) else c
                   for c in d.get("classes", [])]
        return cls(
            language=d.get("language", ""),
            filename=d.get("filename", ""),
            functions=functions,
            classes=classes,
            imports=d.get("imports", []),
            module_docstring=d.get("module_docstring"),
            total_lines=d.get("total_lines", 0),
            parse_success=d.get("parse_success", True),
            error_message=d.get("error_message"),
        )


# ─── Doc Generator Tool ──────────────────────────────────────────

@dataclass
class GenerateDocInput:
    parsed_code: ParseCodeOutput
    output_format: str = "markdown"
    include_examples: bool = True
    doc_style: str = "google"


@dataclass
class FunctionDoc:
    name: str
    signature: str
    description: str
    parameters: List[ParameterInfo] = field(default_factory=list)
    returns: str = "None"
    example: Optional[str] = None
    notes: str = ""


@dataclass
class ClassDoc:
    name: str
    description: str
    constructor_doc: Optional[FunctionDoc] = None
    methods: List[FunctionDoc] = field(default_factory=list)
    attributes: List[str] = field(default_factory=list)


@dataclass
class GenerateDocOutput:
    module_name: str = ""
    language: str = ""
    doc_format: str = "markdown"
    module_description: str = ""
    functions: List[FunctionDoc] = field(default_factory=list)
    classes: List[ClassDoc] = field(default_factory=list)
    rendered_content: str = ""
    generation_success: bool = True
    error_message: Optional[str] = None
    coverage_percent: float = 0.0

    def model_dump(self) -> dict:
        return asdict(self)

    def model_dump_json(self, indent=2) -> str:
        return json.dumps(asdict(self), indent=indent)


# ─── Run / Observability ─────────────────────────────────────────

@dataclass
class ToolCall:
    tool_name: str
    input: Any
    output: Any
    duration_ms: float
    success: bool
    error: Optional[str] = None
    timestamp: str = ""

    def model_dump(self) -> dict:
        return {
            "tool_name": self.tool_name,
            "input": self.input,
            "output": self.output,
            "duration_ms": self.duration_ms,
            "success": self.success,
            "error": self.error,
            "timestamp": self.timestamp,
        }


@dataclass
class AgentMessage:
    role: str
    content: str
    timestamp: str = ""

    def model_dump(self) -> dict:
        return {"role": self.role, "content": self.content, "timestamp": self.timestamp}


@dataclass
class RunRecord:
    run_id: str
    seed: int
    scenario: str
    language: str
    output_format: str
    state_history: List[dict] = field(default_factory=list)
    agent_messages: List[AgentMessage] = field(default_factory=list)
    tool_calls: List[ToolCall] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)
    final_doc: Optional[str] = None
    success: bool = False
    error: Optional[str] = None
    started_at: str = ""
    finished_at: str = ""

    def model_dump_json(self) -> str:
        d = {
            "run_id": self.run_id, "seed": self.seed, "scenario": self.scenario,
            "language": self.language, "output_format": self.output_format,
            "state_history": self.state_history,
            "agent_messages": [m.model_dump() for m in self.agent_messages],
            "tool_calls": [t.model_dump() for t in self.tool_calls],
            "metrics": self.metrics, "final_doc": self.final_doc,
            "success": self.success, "error": self.error,
            "started_at": self.started_at, "finished_at": self.finished_at,
        }
        return json.dumps(d)

    @classmethod
    def from_json(cls, s: str) -> "RunRecord":
        d = json.loads(s)
        msgs = [AgentMessage(**m) for m in d.get("agent_messages", [])]
        tcs = [ToolCall(**t) for t in d.get("tool_calls", [])]
        return cls(
            run_id=d["run_id"], seed=d["seed"], scenario=d["scenario"],
            language=d["language"], output_format=d["output_format"],
            state_history=d.get("state_history", []),
            agent_messages=msgs, tool_calls=tcs,
            metrics=d.get("metrics", {}), final_doc=d.get("final_doc"),
            success=d.get("success", False), error=d.get("error"),
            started_at=d.get("started_at", ""), finished_at=d.get("finished_at", ""),
        )
