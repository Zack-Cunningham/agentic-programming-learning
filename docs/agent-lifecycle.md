# Agent Lifecycle
## Goal
## Plan
## Act
## Observe
## Stop
## Safety Boundary
a lnguage model may suggest a correction, but only the parser determins whether XML is well formed; tools may read only approved sample-data paths
## Worked Example
Goal = check a synthetic Model.xml file 
Plan = list files and choose XML parser
Act = call a read-only parse_xml tool
Observe = parser reports mismatched closing tag
Decision = record XML001 with file and line evidence
Sto9p = report finding; never modify input