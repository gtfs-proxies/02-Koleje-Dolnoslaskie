#!/bin/bash

FILE_LOCATION=/tmp/$FEED_NAME/original
FEED_FILE=$(ls $FILE_LOCATION | sort -r | head -1)

if [ -n "$GITHUB_OUTPUT" ]; then
    echo "GTFS_FILE=$FEED_FILE" >> "$GITHUB_OUTPUT"
fi

unzip -o $FILE_LOCATION/$FEED_FILE -d feed/
