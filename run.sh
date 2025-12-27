#!/bin/bash
# Check if python is installed
if ! command -v python &> /dev/null
then
    echo "Python could not be found"
    exit
fi

# Run the agent
python agent.py
