# Nemotron 3 Ultra / NVIDIA NIM integration

The provider follows NVIDIA's official OpenAI-compatible API reference:

- Model page: https://build.nvidia.com/nvidia/nemotron-3-ultra-550b-a55b
- API reference and deployment examples: https://docs.api.nvidia.com/nim/reference/nvidia-nemotron-3-ultra-550b-a55b
- Official usage cookbook: https://github.com/NVIDIA-NeMo/Nemotron/tree/main/usage-cookbook/Nemotron-3-Ultra
- Tool-calling cookbook: https://github.com/NVIDIA-NeMo/Nemotron/blob/main/usage-cookbook/Nemotron-3-Ultra/OpenScaffoldingResources/README.md

The application uses the hosted NIM endpoint `https://integrate.api.nvidia.com/v1`
and model `nvidia/nemotron-3-ultra-550b-a55b`. Tool calls are restricted to the
allow-list in `modules/ai/orchestrator.py`; the model never receives database
credentials or a SQL connection. The API backend performs tenant scoping, RBAC,
workflow validation and audit logging after the model selects a tool.

Required environment variables:

```env
AI_PROVIDER=nemotron
NEMOTRON_ENABLED=1
NVIDIA_API_KEY=nvapi-...
NVIDIA_BASE_URL=https://integrate.api.nvidia.com/v1
NVIDIA_MODEL=nvidia/nemotron-3-ultra-550b-a55b
NVIDIA_TIMEOUT_SECONDS=90
```

The live smoke test is intentionally skipped unless `NVIDIA_API_KEY` is present.
Do not place the key in source control or send customer credentials in prompts.
