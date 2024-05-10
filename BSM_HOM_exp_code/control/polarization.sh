#!/bin/bash

run_artiq=true
current_epoch=$(date +%s)
st=$(date)
echo 'Script started at '$st
#target_epoch=$(date -d '04/20/2024 16:00' +%s)

echo 'Actually running ARTIQ? '$run_artiq


# Step 1
echo 'Calibration mode... (Step I)'

if [ "$run_artiq" = true ]; then
    echo 'Switch and Mirror'
    artiq_run fix_channel_control.py toggle_switch=True toggle_mirror=True
    sleep 5
fi

target_epoch=$(date --date='4 minutes' +%s)
sleep_seconds=$(( $target_epoch - $current_epoch ))

echo 'ARTIQ trigger with delay only ('$sleep_seconds' seconds)'
if [ "$run_artiq" = true ]; then
    artiq_run trigger_only.py \
 	      n_runs=0 \
 	      toggle_no_delay_trigger=False \
 	      toggle_trigger_with_delay=True \
 	      delay_duration=1 \
 	      pulse_duration=7000 & \
	sleep $sleep_seconds; kill $!
else
    sleep $sleep_seconds
fi

sleep 1
current_epoch=$(date +%s)
echo 'Step I completed, time now is '$(date)

echo 'Step II starting... time now is '$(date)
echo 'Calibration mode... (Step II)'
current_epoch=$(date +%s)
target_epoch=$(date --date='7 minutes' +%s)
sleep_seconds=$(( $target_epoch - $current_epoch ))

echo 'ARTIQ trigger no delay only ('$sleep_seconds' seconds)'
if [ "$run_artiq" = true ]; then
    artiq_run trigger_only.py \
	      n_runs=0 \
	      toggle_no_delay_trigger=True \
	      toggle_trigger_with_delay=False \
	      delay_duration=1 \
	      pulse_duration=7000 & \
	sleep $sleep_seconds; kill $!
else
    sleep $sleep_seconds
fi
    
if [ "$run_artiq" = true ]; then
    artiq_run fix_channel_control.py toggle_switch=True toggle_mirror=True
    sleep 5
fi


echo 'Measurement'
if [ "$run_artiq" = true ]; then
    ./sweep.sh
fi
echo 'Sleeping additional 360 seconds'
sleep 360

current_epoch=$(date +%s)
echo 'Step II completed, time now is '$(date)

for (( COUNTER=0; COUNTER<=7; COUNTER+=1 )); do
    echo 'Step III starting iteration '$COUNTER', time now is '$(date)
    echo 'Calibration mode... (Step III)'
    current_epoch=$(date +%s)

    if [ "$run_artiq" = true ]; then
	artiq_run fix_channel_control.py toggle_switch=True toggle_mirror=True
	sleep 5
    fi
    
    target_epoch=$(date --date='10 minutes' +%s)
    sleep_seconds=$(( $target_epoch - $current_epoch ))

    echo 'ARTIQ trigger no delay only ('$sleep_seconds' seconds)'
    if [ "$run_artiq" = true ]; then
	artiq_run trigger_only.py \
		  n_runs=0 \
		  toggle_no_delay_trigger=True \
		  toggle_trigger_with_delay=False \
		  delay_duration=1 \
		  pulse_duration=7000 & \
	    sleep $sleep_seconds; kill $!
    else
	sleep $sleep_seconds
    fi
    
    if [ "$run_artiq" = true ]; then
	artiq_run fix_channel_control.py toggle_switch=True toggle_mirror=True
	sleep 5
    fi

    echo 'Measurement'
    if [ "$run_artiq" = true ]; then
	./sweep.sh
    fi
    echo 'Sleeping additional 360 seconds'
    sleep 360
done
