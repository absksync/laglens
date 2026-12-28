# LagLens

An automated Wi-Fi performance testing framework for evaluating
network responsiveness, throughput and reliability under
controlled traffic conditions.

## Overview

LagLens investigates how wireless network performance changes
as traffic load increases.

The objective is to determine the highest sustainable throughput
a wireless connection can deliver while maintaining acceptable
latency and reliability for interactive applications.

## Problem Statement

High network throughput does not necessarily guarantee a
responsive network connection.

Background downloads, uploads and network congestion can
introduce significant latency variations that affect online
gaming, video conferencing and other real-time applications.

LagLens aims to investigate these conditions through repeatable
network experiments and quantitative performance analysis.

## Planned Features

- Wi-Fi connection information collection
- Baseline latency measurement
- TCP throughput testing
- UDP performance testing
- Controlled traffic generation
- Latency under load analysis
- Packet loss measurement
- Latency variation analysis
- Automated bandwidth recommendations
- Interactive performance visualization
- Experimental report generation

## Experimental Architecture

| Component | Responsibility |
|-----------|----------------|
| MacBook | Network client and test controller |
| Android smartphone | Wireless access point and traffic server |
| iPerf3 | Controlled traffic generation |
| Python | Test automation and performance analysis |

## Technology Stack

- Python 3.13
- iPerf3
- Socket Programming
- Asyncio
- Termux
- Git

## Project Structure

| Directory | Description |
|-----------|-------------|
| laglens | Core networking and application modules |
| tests | Automated software tests |
| data | Experimental measurement datasets |

## Development Setup

### Clone the repository

```bash
git clone https://github.com/absksync/laglens.git
cd laglens
```

### Create a virtual environment

```bash
python3.13 -m venv .venv
source .venv/bin/activate
```

### Install iPerf3 on macOS

```bash
brew install iperf3
```

### Verify installation

```bash
python --version
iperf3 --version
```

## Development Roadmap

- [x] Repository initialization
- [x] Development environment configuration
- [x] Initial project structure
- [ ] Network connectivity verification
- [ ] Baseline latency measurement
- [ ] TCP and UDP traffic generation
- [ ] Automated load testing
- [ ] Wi-Fi performance analysis
- [ ] Bandwidth recommendation engine
- [ ] Interactive dashboard
- [ ] Experimental validation

## Project Status

Under active development.

## Author

Abhishek Kumar Singh