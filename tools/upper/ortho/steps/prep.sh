#!/bin/bash
# prep.sh BOARD OUT : dump with the options of this job
O=~/Projects/mira-afe/tools/upper/ortho; s='{slash}'
python3 $O/dump.py $1 $2 --fixed RESET_N,I2C_SCL,I2C_SDA --also "Net-(D512-K1${s}A2),Net-(U403A-+),Net-(U503B-+),Net-(U503A-+),Net-(D510-K1${s}A2)" --new "SLOT_ID0=U201.F14-U219.1,SLOT_ID0=J101.255-U201.F14,SLOT_ID1=U201.F13-U219.2,SLOT_ID1=J101.256-U219.2,SLOT_ID2=U201.D14-U219.3,SLOT_ID2=J101.257-U219.3,Net-(D424-K1${s}A2)=D424.3-U401.6,Net-(D424-K1${s}A2)=U401.6-R456.2,Net-(D424-K1${s}A2)=U401.6-C432.1,Net-(D425-K1${s}A2)=U401.5-C432.2,Net-(D425-K1${s}A2)=U401.5-R457.2,Net-(D425-K1${s}A2)=U401.5-D425.3" 2>&1 | grep -v "Debug\|GetWidth\|leak"
