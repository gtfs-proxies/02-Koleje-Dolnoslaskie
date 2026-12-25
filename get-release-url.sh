#!/bin/bash

#
# get URL to download latest GTFS feed
#

RELEASE_URL=https://kd.kiedyprzyjedzie.pl/gtfs/kd_sample/google_transit.zip

if [ -n "$RELEASE_URL" ]
then
    echo $RELEASE_URL
fi
