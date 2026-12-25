#!/bin/bash

# Download the railway tracks of OpenStreetMap in all regions that the trains run through:
#
#   download-tracks.sh tracks.osm.pbf
#
# Needs osmium-tool. Downloads about 2 GB from Geofabrik and keeps a few megabytes.

set -euo pipefail

TARGET=$1
REGIONS=(
    poland/dolnoslaskie
    poland/lubuskie
    poland/opolskie
    poland/wielkopolskie
    poland/zachodniopomorskie # Szczecin, Świnoujście
    germany/brandenburg       # Cottbus, Lübben
    germany/sachsen           # Görlitz, Dresden
    czech-republic            # Liberec, Trutnov, Lichkov
)
# The extracts of a day appear one after the other around midnight UTC. Two days later all of
# them are there, and they show the same state of the map.
DATE=$(date -u -d '2 days ago' +%y%m%d)
CURL=(curl --fail --silent --show-error --location --retry 8 --retry-all-errors)

mkdir -p "$(dirname "$TARGET")"
WORK=$(mktemp -d "$TARGET.XXXXXX")
trap 'rm -rf "$WORK"' EXIT
EXTRACT="$WORK/extract.osm.pbf"

for REGION in "${REGIONS[@]}"; do
    URL="https://download.geofabrik.de/europe/$REGION-$DATE.osm.pbf"
    echo "$URL"
    "${CURL[@]}" --max-time 1500 --output "$EXTRACT" "$URL"
    MD5=$("${CURL[@]}" --max-time 60 "$URL.md5")
    echo "${MD5%% *}  $EXTRACT" | md5sum --check --quiet
    osmium tags-filter --no-progress --overwrite --output "$WORK/$(basename "$REGION").tracks.osm.pbf" \
        "$EXTRACT" w/railway=rail,light_rail,narrow_gauge
done
osmium merge --no-progress --output "$WORK/tracks.osm.pbf" "$WORK"/*.tracks.osm.pbf
mv "$WORK/tracks.osm.pbf" "$TARGET"
echo "Tracks as of $DATE: $(du -h "$TARGET" | cut -f1)"
