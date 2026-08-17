#!/bin/bash
set -e

# Color codes for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Activate venv
if [ -d ".venv" ]; then
    source .venv/bin/activate
else
    echo "Error: .venv not found. Please run 'python3 -m venv .venv && pip install -e .'"
    exit 1
fi

CONFIG_FILE="${1:-events/tc2026/t.yaml}"
OUTPUT_DIR="${2:-$HOME/dev_data/commtools}"

echo -e "${BLUE}╔════════════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║          Shift Schedule - Generate All Outputs                         ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════════════╝${NC}\n"

echo -e "${YELLOW}Configuration:${NC}"
echo "  Config file: $CONFIG_FILE"
echo "  Output dir:  $OUTPUT_DIR"
echo ""

# Create output directory if it doesn't exist
mkdir -p "$OUTPUT_DIR"

# Step 1: Validate configuration
echo -e "${YELLOW}Step 1: Validating configuration...${NC}"
if shiftplan validate "$CONFIG_FILE"; then
    echo -e "${GREEN}✓ Configuration valid${NC}\n"
else
    echo -e "Error: Configuration validation failed"
    exit 1
fi

# Step 2: Generate schedule (with CSV export)
echo -e "${YELLOW}Step 2: Generating shift schedule...${NC}"
CSV_PATH="$OUTPUT_DIR/shiftplan_export.csv"
if shiftplan solve "$CONFIG_FILE" --export "$CSV_PATH"; then
    echo -e "${GREEN}✓ Schedule generated${NC}"
    echo -e "  Exported: $CSV_PATH\n"
else
    echo -e "Error: Schedule generation failed"
    exit 1
fi

# Step 3: Generate all rosters and exports
echo -e "${YELLOW}Step 3: Generating rosters and exports...${NC}"

python3 - "$CSV_PATH" "$OUTPUT_DIR" <<'PYTHON_EOF'
import sys
from pathlib import Path
from shiftplan.export import export_all

csv_path = Path(sys.argv[1])
output_dir = Path(sys.argv[2])

print()  # Blank line
export_all(csv_path, output_dir)

PYTHON_EOF

echo -e "${GREEN}✓ All exports generated${NC}\n"

# Summary
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║                         Generation Complete                            ║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${GREEN}Output files:${NC}"
echo "  • $OUTPUT_DIR/shiftplan_export.csv"
echo "  • $OUTPUT_DIR/shiftplan_export.xlsx"
echo "  • $OUTPUT_DIR/shiftplan_schedule.xlsx"
echo "  • $OUTPUT_DIR/employee_rosters.xlsx"
echo "  • $OUTPUT_DIR/employee_roster.csv"
echo "  • $OUTPUT_DIR/employee_roster.xlsx"
echo ""
