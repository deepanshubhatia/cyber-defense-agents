# Cyber Defense Arena - Simulation Disclaimer

## Important Notice

**This system is a SIMULATION, NOT a real penetration testing tool.**

## What This System Actually Does

This is an **offline simulation environment** designed for training and research purposes:

- Uses **synthetic data** defined in JSON configuration files
- Simulates assets like "Apache 2.4.49" or "MySQL 5.7" (not real systems)
- References predefined CVEs (e.g., CVE-2021-41773) with severity scores
- Applies **deterministic simulation rules** - not actual exploits
- Generates **simulated logs** - not real system logs
- Calculates outcomes based on **probability** (CVE severity determines success chance)

## How It Works

1. **Red Team Agent**: Analyzes attack graphs and plans hypothetical attacks
2. **Blue Team Agent**: Analyzes simulated logs and plans defenses
3. **Environment**: Updates state based on probability calculations, not real exploits
4. **Judge Agent**: Evaluates effectiveness using simulated metrics

## What It Does NOT Do

- ❌ Scans real websites or networks
- ❌ Executes actual exploits
- ❌ Accesses real systems or data
- ❌ Performs real penetration testing
- ❌ Interacts with live infrastructure

## Purpose

This simulation is designed for:
- Training cybersecurity professionals
- Research on attack-defense strategies
- Testing defensive playbooks
- Understanding attack graph theory
- Developing AI agents for security research

## Safety

This system operates entirely in isolation with no network connectivity required. All operations are contained within the simulation environment.

---

**Last Updated**: Generated on request to clarify the simulation nature of this system.
