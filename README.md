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

 - validate the request file and environment variables
 - obtain the Cisco DNA Center auth token
 - retrieve the list of commands supported by Cisco DNA Center
 - validate that all requested commands are supported (aborts with a list of unsupported commands if not)
 - for each device: verify it exists in the DNA Center inventory, execute the commands, and display output grouped by status
 - unknown/unmanaged devices are skipped with a descriptive message and execution continues for remaining devices

**Requirements**

```
pip install -r requirements.txt
```

**Environment Variables**

Set the following environment variables before running the script:

```
export CATC_URL=https://your-dnac-host
export CATC_USER=your-username
export CATC_PASS=your-password
```

You can use the provided `catc.sh` as a template — copy it, fill in your values, and source it:

```
source catc.sh
```

**Request File**

Create a JSON file with a list of hostnames and a list of commands:

```json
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
```

A sample request file (`commands.json`) is included in the repository.

**Constraints**

- The maximum number of commands per run is 5.
- All commands must be supported by the DNA Center Command Runner API. If any are unsupported, the script prints the full list and exits without executing anything.
- Devices not found in the DNA Center inventory are skipped; all other devices in the request are still processed.

**Running the Script**

```
python command_runner.py <request_file.json>
```

Example:

```
python command_runner.py commands.json
```

Exit code `0` on success, `1` if unsupported commands are detected.

**Sample Output**

```
Application "command_runner.py" Run Started

Executing 2 command(s) on device "PDX-9300"

Results for device: PDX-9300

SUCCESS:

Command: show version
...

Command: show ip interface brief
...

Skipping device "PDX-9500" because it was not found in Cisco DNA Center inventory


End of Application "command_runner.py" Run
```

Output for each device is grouped by status: `SUCCESS`, `FAILURE`, and `BLACKLISTED`.

**License**

This project is licensed to you under the terms of the [Cisco Sample Code License](./LICENSE).
