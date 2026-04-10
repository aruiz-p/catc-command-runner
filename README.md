# Cisco DNA Center Command Runner


This Python script returns the output of CLI commands sent to Cisco Network Devices managed by DNA Center.
Commands are sent using the Cisco DNA Center Command Runner APIs.

**Cisco Products & Services:**

- Cisco DNA Center
- Cisco Network Devices Managed by Cisco DNA Center

**Tools & Frameworks:**

- Python environment

**Usage**

This script executes one or more CLI commands for one or more devices from a JSON file:

 - obtain the Cisco DNA Center auth token
 - retrieve the list of commands keywords supported by Cisco DNA Center
 - identify if each command is supported
 - validate each device is managed by Cisco DNA Center
 - execute commands on each specified device
 - retrieve the file with the command output

Set required environment variables:

CATC_URL=https://your-dnac-host
CATC_USER=your-username
CATC_PASS=your-password

Create a request file with one hostname list and one command list:

{
	"hostnames": [
		"PDX-9300",
		"PDX-9500"
	],
	"commands": [
		"show version",
		"show ip interface brief"
	]
}

Important:
- The global maximum number of commands per run is 5 (across all devices combined).
- If any command is unsupported, no commands are executed.
- Unknown devices are skipped.

Run the script using:

$ python command_runner.py request.json

Example:
python command_runner.py commands.json

**Sample Output**

Executing 2 command(s) on device "PDX-9300"

Results for device: PDX-9300

SUCCESS:

Command: show version
...

Command: show ip interface brief
...


End of Application "command_runner.py" Run

**License**

This project is licensed to you under the terms of the [Cisco Sample Code License](./LICENSE).
