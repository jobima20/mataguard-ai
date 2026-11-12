# MataGuard AI - User Testing Guide

## Overview
This guide provides comprehensive testing procedures for the MataGuard AI web application, focusing on rural use cases and low-resource constraints.

## Pre-Testing Setup

### Test Devices
- **Primary**: Android phone (4GB RAM or less, 2-3 years old)
- **Secondary**: iPhone SE or older model
- **Desktop**: Chrome browser with mobile emulation

### Network Simulation
1. **Chrome DevTools**:
   - Open F12 → Network tab
   - Set throttling to "Slow 3G" or "Fast 3G"
   - Enable "Disable cache" during testing

2. **Connection Types to Test**:
   - Slow 3G (400ms RTT, 400kb/s down, 400kb/s up)
   - Fast 3G (562ms RTT, 1.6Mb/s down, 750kb/s up)  
   - Offline (disable network completely)
   - Intermittent (toggle network on/off randomly)

## Test Scenarios

### Scenario 1: First-Time User Journey
**Objective**: Test complete user onboarding and first assessment

**Steps**:
1. Open app on mobile device
2. Check initial load time (should be <3 seconds on 3G)
3. Navigate through landing page
4. Start assessment without registration
5. Complete 3-step form using voice input for at least 2 fields
6. Submit and view results

**Success Criteria**:
- [ ] Page loads in <3 seconds on 3G
- [ ] All text is readable (18px+ font size)
- [ ] Voice input works for Age and Blood Pressure fields
- [ ] Progress bar updates correctly
- [ ] Results display with color-coded risk level
- [ ] Recommendations are appropriate for risk level

**Common Issues**:
- Voice recognition fails on older browsers (fallback: manual input)
- Slow loading images (should be <10KB WebP)
- Form validation errors not clear enough

### Scenario 2: Offline Usage
**Objective**: Test offline functionality and data persistence

**Steps**:
1. Complete one assessment online
2. Disconnect internet (airplane mode)
3. Fill out new assessment form
4. Submit assessment (should save locally)
5. View previous results (should load from cache)
6. Reconnect internet
7. Check if offline assessment syncs

**Success Criteria**:
- [ ] Offline indicator appears when disconnected
- [ ] Assessment form saves to localStorage
- [ ] Previous results load from cache
- [ ] Page remains functional offline
- [ ] Data syncs when reconnected
- [ ] No data loss during offline period

**Test Commands**:
