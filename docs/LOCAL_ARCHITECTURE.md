# MSR Tech AI Keyboard — Standalone Local Architecture

## Product boundary

MSR Tech AI Keyboard is the application. Its local inference runtime is loaded
inside the same desktop process. It does not use Ollama, a cloud model endpoint,
or a separate local HTTP inference server.

## Runtime flow

```text
PySide6 Desktop UI
       |
       v
Conversation Controller
       |
       v
AIProvider interface
       |
       v
LocalAIProvider
       |
       v
LocalInferenceEngine
       |
       v
llama.cpp native inference library (in-process)
       |
       v
User-selected GGUF model on local disk
```

## Application modules

| Module | Responsibility |
|---|---|
| `ui/` | Desktop windows, chat, settings, model status |
| `core/` | Typed contracts, configuration, logging |
| `services/` | Command routing, permissions, orchestration |
| `providers/` | Local AI provider interface and implementations |
| `runtime/` | Embedded inference engine lifecycle |
| `models/` | GGUF storage, validation, model catalog and download |
| `memory/` | Planned local conversation and preference storage |
| `voice/` | Planned offline speech recognition and speech output |
| `automation/` | Planned keyboard, Windows UI and browser automation |
| `security/` | Planned permissions, confirmation and audit boundaries |

## Offline behavior

- Model download requires internet once; model execution does not.
- Public model repositories do not require an API key.
- The model is loaded from a local GGUF file.
- Chat inference happens in the application process.
- No background model server is started.
- No command text is sent to a cloud AI provider by the local runtime.

## Model and hardware considerations

The model weights are separate from the application installer because they are
large and have their own licenses. Users select a model compatible with their
RAM and operating system. Quantized GGUF models reduce storage and memory needs,
but quality and speed vary by model, quantization, CPU, and available GPU support.

CPU inference is the initial baseline. GPU offload is hardware/build-specific
and must not be advertised as enabled until tested on the target computer.

## Trust boundaries

The language model only generates text and proposed actions. It does not receive
unrestricted operating-system access. Future automation tools must use typed
commands, least-privilege adapters, allowlists, visible action previews, and
explicit confirmation for consequential actions such as submitting forms,
sending messages, purchases, or deleting files.
