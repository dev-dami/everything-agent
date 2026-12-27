# Infrastructure

Sandboxes, runtimes, containers and VMs.

<!-- generated:start -->
| Resource | What it is | Use it when | Level | License | Status |
|---|---|---|---|---|---|
| [Agent Sandbox](https://github.com/kubernetes-sigs/agent-sandbox) | Kubernetes SIG Apps project with a Sandbox custom resource and controller for isolated, stateful, single-instance workloads. | You run agent runtimes on Kubernetes and want a standard sandbox API. | Advanced | Apache-2.0 | Active |
| [BoxLite](https://github.com/boxlite-ai/boxlite) | Embeddable micro-VM runtime that runs any OCI image and keeps its state across agent turns. | You want hardware isolation without a daemon, inside your own app. | Intermediate | Apache-2.0 | Active |
| [Cloudflare Sandbox SDK](https://github.com/cloudflare/sandbox-sdk) | SDK for running sandboxed code environments on Cloudflare's edge network. | You already deploy on Cloudflare and need a place for agents to run code. | Intermediate | Custom | Active |
| [CubeSandbox](https://github.com/TencentCloud/CubeSandbox) | Self-hosted sandbox service built on RustVMM and KVM, compatible with the E2B SDK. | You want to host many hardware-isolated sandboxes yourself with an E2B-style API. | Advanced | Custom | Active |
| [E2B](https://github.com/e2b-dev/E2B) | Open-source secure cloud environments where agents can run code and tools. | You want a hosted or self-hosted sandbox API with ready SDKs. | Beginner | Apache-2.0 | Active |
| [Firecracker](https://github.com/firecracker-microvm/firecracker) | Virtual machine monitor that starts small, secure microVMs quickly. | You are building your own sandbox layer and want KVM-based isolation. | Advanced | Apache-2.0 | Active |
| [gVisor](https://github.com/gvisor/gvisor) | Application kernel for containers that intercepts system calls to add a security boundary. | You want stronger isolation than plain containers without a full VM. | Advanced | Apache-2.0 | Active |
| [Kata Containers](https://github.com/kata-containers/kata-containers) | Container runtime that runs each pod or container in a lightweight virtual machine. | You want VM isolation while keeping container tooling and Kubernetes. | Advanced | Apache-2.0 | Active |
| [Microsandbox](https://github.com/superradcompany/microsandbox) | Local-first microVM runtime for untrusted workloads such as agents and user code, with fork and snapshot. | You want to run agent code in microVMs on your own Linux, macOS or Windows machine. | Intermediate | Apache-2.0 | Active |
| [NVX](https://github.com/microsoft/nvx) | Ultra-light micro-VM sandbox from Microsoft Research for running untrusted workloads with hardware isolation. | You want a lightweight VM boundary around code an agent runs. | Advanced | MIT | Active |
| [OpenSandbox](https://github.com/opensandbox-group/OpenSandbox) | Sandbox runtime with one API for running code, commands, files and browsers, on Docker or Kubernetes. | You want self-hosted sandboxes with multi-language SDKs. | Intermediate | Apache-2.0 | Active |
| [Sandcastle](https://github.com/mattpocock/sandcastle) | TypeScript library that runs a coding agent inside a sandbox so it can work unattended. | You want to leave a coding agent running in isolation and review its commits later. | Intermediate | MIT | Active |
| [Wasmer](https://github.com/wasmerio/wasmer) | WebAssembly runtime that can serve as a fast, lightweight sandbox for apps and agents. | You want capability-limited sandboxes based on WebAssembly rather than VMs. | Advanced | MIT | Active |
<!-- generated:end -->
