###############################################################################
#
# Georg Bauer
# 20.10.2025
#
# Analyze log files of spice created with .meas-function.
# Only for files with step information.
#
# Usage:
# ./analyzeSpiceLog.py FILENAME
#
# Version: 0.1
#
###############################################################################

import sys
import os
import re
import matplotlib.pyplot as plt

def parse_db_phase(s):
  """Parse a token like '(42.1588411148dB,-38.6975900851Â°)' or
  '42.1588411148dB,-38.6975900851°' and return (db_value, deg_value).

  The function is robust to stray encoding artifacts (e.g. 'Â') before the
  degree symbol, extra punctuation, and whitespace. If the phase cannot be
  found it returns (db, None). Raises ValueError if no numeric magnitude is
  present.
  """
  if s is None:
    raise ValueError("input is None")
  # Remove common encoding artifact used before the degree sign and any
  # invisible replacement characters
  s = s.replace('\u00C2', '')
  s = s.replace('\ufffd', '')
  s = s.strip()

  # Try a targeted regex: number + 'dB' then later number + optional junk + '°'
  m = re.search(r"([+-]?\d+(?:\.\d+)?)\s*dB\b.*?([+-]?\d+(?:\.\d+)?)\s*[^0-9\-+\.]*°",
                s, flags=re.IGNORECASE)
  if m:
    db = float(m.group(1))
    deg = float(m.group(2))
    return db, deg

  # Fallback: find all plain floats in the token and use the first two
  nums = re.findall(r"[+-]?\d+(?:\.\d+)?", s)
  if len(nums) >= 2:
    return float(nums[0]), float(nums[1])
  if len(nums) == 1:
    return float(nums[0]), None
  raise ValueError("no numeric values found in token: {}".format(s))

############################################################################
# check input parameters
############################################################################
if len(sys.argv) > 2:
  print("Error: Wrong number of parameters!")
  print("Usage: FILENAME")
  exit(1)
if len(sys.argv) < 2:
  print("Error: No filename given.")
  print("Usage: FILENAME")
  exit(1)
if not os.path.isfile(sys.argv[1]):
  print("Error: Can't find file!")
  print("Please check filename: " + sys.argv[1])
  exit(1)

############################################################################
# read file and safe as line list
############################################################################
filename = sys.argv[1]
log = open(filename, "r")

actualLine = log.readline()
acutalLineNumber = 1
lines = [actualLine]
lineNumber = [acutalLineNumber]

# parse file line by line
print(">>> start of file:")
while actualLine:
  print("line {}: {}".format(acutalLineNumber, actualLine.strip()))
  actualLine = log.readline()
  acutalLineNumber += 1
  lines.append(actualLine)
  lineNumber.append(acutalLineNumber)
print("<<< end of file:")

####################################################
# Find step params
####################################################
# find ".step" in lines, safe lines in lineFound
stepText = ".step"
index = 1 # start with line 1
lineFound = []
for line in lines:
  if line.find(stepText) == 0: # find-function returns -1 if no string is found, 0 if string is found
    lineFound.append(index)
  #print(line.find(stepText)) #debug
  index += 1

#print("'.step' found in line:") #debug
#print(lineFound) #debug

if lineFound == []:
  print("No step information found in file.")
  exit(1)
else:
  # get name of step parameter
  actualLine = lines[lineFound[0]-1]
  equalSignPosition = actualLine.find("=")
  stepName = actualLine[len(stepText)+1:equalSignPosition]
  print("Step name: " + stepName) #debug
  stepValues = []
  for index in lineFound:
    actualLine = lines[index-1]
    #print(actualLine) #debug
    stepValues.append(float(actualLine[equalSignPosition+1:]))

    #print(stepValues) #debug

  if stepValues == []:
    print("No step values found in file.")
    exit(1)
  else:
    print("Following step values found in file:")
    print(stepValues)
    stepNumber = len(stepValues)

####################################################
# Find measurement set's: names and values
####################################################
# find "Measurement:" in lines, safe lines in lineFound
stepText = "Measurement:"
index = 1 # start with line 1
lineFound = []
for line in lines:
  if line.find(stepText) == 0: # find-function returns -1 if no string is found, 0 if string is found
    lineFound.append(index)
  #print(line.find(stepText)) #debug
  index += 1

if lineFound == []:
  print("No measurement values found in file.")
  exit(1)
else:
  # initialize list for dict
  measSet = []
  id = 0
  for index in lineFound:
    actualLine = lines[index-1]
    #print(actualLine) #debug
    # get name(s) of measurement set
    actualMeasSetName = actualLine.split()[1]

    # get section information of measurement set
    actualLine = lines[index]
    #print(actualLine) # debug
    section = actualLine.split()[1]

    values = []
    # get value(s) of measurement set
    for valueIndex in range(index+1,index+1+stepNumber):
      actualLine = lines[valueIndex]
      #print(actualLine) #debug
      if 'dB' in actualLine and '°' in actualLine:
        # Example actualLine: '     1\t(42.1588411148dB,-38.6975900851Â°)\n'
        # Split off the value token after the tab or whitespace joining columns
        parts = actualLine.split()
        if len(parts) < 2:
          # nothing to parse, append None to preserve indexing
          values.append(None)
          continue
        token = parts[1]
        try:
          db, deg = parse_db_phase(token)
          # store a tuple (dB, degrees)
          values.append((db, deg))
        except ValueError:
          # fallback: try to parse the second column as a plain float
          try:
            values.append((float(parts[1]), None))
          except Exception:
            values.append(None)
      else:
        values.append(float(actualLine.split()[1]))

    if values == []:
      print("No values found for measurement set: " + actualMeasSetName)

    # save data, see dict structure
    newMeasSet = {'id': id,
                  'name': actualMeasSetName,
                  'section': section,
                  'values': values}
    measSet.append(newMeasSet)
    id += 1
  if len(measSet) == 0:
    print("No measurement set found in file.")
    exit(1)
  else:
    print("Following measurement set found in file:")
    for setup in measSet:
      print(setup['name'])

####################################################
# Plot Values
####################################################
for set in measSet:
  #print(set['id'])#debug
  plt.figure(id)
  plt.plot(stepValues, set['values'])
  plt.ylabel(set['section'])
  plt.xlabel(stepName)
  plt.title(set['name'])
  plt.grid('on')
  plt.show()
print("Analyzation done.")