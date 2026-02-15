#!/bin/bash
# Archive old test results to keep benchmarks folder organized

ARCHIVE_DIR="results/archive"
mkdir -p "$ARCHIVE_DIR"

# Archive old test_batch_logging directories (keep last 5)
echo "Archiving old test results..."
cd results

# Count test_batch_logging directories
COUNT=$(find . -maxdepth 1 -type d -name "test_batch_logging_*" | wc -l | tr -d ' ')

if [ "$COUNT" -gt 5 ]; then
    # Get oldest directories (excluding the 5 most recent)
    OLDEST=$(find . -maxdepth 1 -type d -name "test_batch_logging_*" -printf '%T@ %p\n' | sort -n | head -n -5 | cut -d' ' -f2-)

    if [ -n "$OLDEST" ]; then
        echo "Moving $((COUNT - 5)) old test directories to archive..."
        echo "$OLDEST" | while read dir; do
            if [ -d "$dir" ]; then
                mv "$dir" "$ARCHIVE_DIR/"
                echo "  Archived: $dir"
            fi
        done
    fi
else
    echo "Only $COUNT test directories found, keeping all."
fi

echo "Cleanup complete. Archived directories in: $ARCHIVE_DIR"
