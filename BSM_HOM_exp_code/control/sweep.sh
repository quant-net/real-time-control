#!/bin/bash

for (( COUNTER=-30; COUNTER<=30; COUNTER+=2 )); do
    offset=$((90242+$COUNTER))
    echo $offset
    artiq_run time_scanning+time_tagging.py n_runs=100000 measurement=1 offset=$offset
done

    
