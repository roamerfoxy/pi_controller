# Pi Controller

A 3-layered Raspberry Pi application for controlling an ST7789 LCD display and monitoring system status.

## Features
- Drivers Layer for Display and Input management.
- Window Manager with DateTime and System Status windows.
- App Controller for main loop and state coordination.

## Installation

This project uses `uv` for dependency management.

```bash
# Clone the repository
git clone <repo-url>
cd pi_controller

# Sync dependencies
uv sync
```

## Usage

```bash
uv run pi-controller
```

## Controls
- **Joystick Left/Right**: Switch between windows.
- **Joystick Down**: Reset to Date/Time window.
