#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""

Cisco DNA Center Command Runner

Copyright (c) 2019 Cisco and/or its affiliates.

This software is licensed to you under the terms of the Cisco Sample
Code License, Version 1.1 (the "License"). You may obtain a copy of the
License at

               https://developer.cisco.com/docs/licenses

All use of the material herein must be in accordance with the terms of
the License. All rights not expressly granted by the License are
reserved. Unless required by applicable law or agreed to separately in
writing, software distributed under the License is distributed on an "AS
IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express
or implied.

"""

__author__ = "Gabriel Zapodeanu TME, ENB"
__email__ = "gzapodea@cisco.com"
__version__ = "0.1.0"
__copyright__ = "Copyright (c) 2019 Cisco and/or its affiliates."
__license__ = "Cisco Sample Code License, Version 1.1"


import requests
import json
import urllib3
import time
import sys
import os

from urllib3.exceptions import InsecureRequestWarning  # for insecure https warnings
from requests.auth import HTTPBasicAuth  # for Basic Auth

urllib3.disable_warnings(InsecureRequestWarning)  # disable insecure https warnings

MAX_TOTAL_COMMANDS = 5
TASK_POLL_TIMEOUT_SECONDS = 120


def pprint(json_data):
    """
    Pretty print JSON formatted data
    :param json_data: data to pretty print
    :return None
    """
    print(json.dumps(json_data, indent=4, separators=(' , ', ' : ')))


def load_dnac_env_config():
    """
    Load Cisco DNA Center settings from environment variables.
    :return: tuple (dnac_url, dnac_auth)
    :raises ValueError: if required environment variables are missing
    """
    dnac_url = os.environ.get('CATC_URL', '').strip()
    dnac_user = os.environ.get('CATC_USER', '').strip()
    dnac_pass = os.environ.get('CATC_PASS', '').strip()

    missing = []
    if not dnac_url:
        missing.append('CATC_URL')
    if not dnac_user:
        missing.append('CATC_USER')
    if not dnac_pass:
        missing.append('CATC_PASS')

    if missing:
        raise ValueError(
            'Missing required environment variables: ' + ', '.join(missing)
        )

    return dnac_url.rstrip('/'), HTTPBasicAuth(dnac_user, dnac_pass)


def get_dnac_jwt_token(dnac_url, dnac_auth):
    """
    Create the authorization token required to access Cisco DNA Center
    Call to Cisco DNA Center - /api/system/v1/auth/login
    :param dnac_auth - Cisco DNA Center Basic Auth string
    :return Cisco DNA Center Token
    """
    url = dnac_url + '/dna/system/api/v1/auth/token'
    header = {'content-type': 'application/json'}
    response = requests.post(url, auth=dnac_auth, headers=header, verify=False)
    response_json = response.json()
    dnac_jwt_token = response_json['Token']
    return dnac_jwt_token


def get_all_device_info(dnac_url, dnac_jwt_token):
    """
    The function will return all network devices info
    :param dnac_jwt_token: Cisco DNA Center token
    :return: Cisco DNA Center device inventory info
    """
    url = dnac_url + '/dna/intent/api/v1/network-device'
    header = {'content-type': 'application/json', 'x-auth-token': dnac_jwt_token}
    all_device_response = requests.get(url, headers=header, verify=False)
    all_device_info = all_device_response.json()
    return all_device_info['response']


def get_device_id_name(device_name, dnac_url, dnac_jwt_token):
    """
    This function will find the Cisco DNA Center device id for the device with the name {device_name}
    :param device_name: device hostname
    :param dnac_jwt_token: Cisco DNA Center token
    :return: Cisco DNA Center device id
    """
    device_id = None
    device_list = get_all_device_info(dnac_url, dnac_jwt_token)
    for device in device_list:
        if device['hostname'] == device_name:
            device_id = device['id']
    return device_id


def get_legit_cli_command_runner(dnac_url, dnac_jwt_token):
    """
    This function will get all the legit CLI commands supported by the {command runner} API
    :param dnac_jwt_token: Cisco DNA Center token
    :return: list of supported CLI commands
    """
    url = dnac_url + '/dna/intent/api/v1/network-device-poller/cli/legit-reads'
    header = {'content-type': 'application/json', 'x-auth-token': dnac_jwt_token}
    response = requests.get(url, headers=header, verify=False)
    response_json = response.json()
    cli_list = response_json['response']
    return cli_list


def get_content_file_id(file_id, dnac_url, dnac_jwt_token):
    """
    This function will download the file specified by the {file_id}
    :param file_id: file id
    :param dnac_jwt_token: Cisco DNA Center token
    :return: file
    """
    url = dnac_url + '/dna/intent/api/v1/file/' + file_id
    header = {'content-type': 'application/json', 'x-auth-token': dnac_jwt_token}
    response = requests.get(url, headers=header, verify=False, stream=True)
    response_json = response.json()
    return response_json


def extract_file_id(progress):
    """
    Extract fileId from task progress payload.
    :param progress: task progress string
    :return: fileId string or None if unavailable
    """
    if not isinstance(progress, str) or not progress.strip():
        return None

    try:
        progress_data = json.loads(progress)
    except json.JSONDecodeError:
        return None

    if not isinstance(progress_data, dict):
        return None

    return progress_data.get('fileId')


def get_output_command_runner(commands, device_name, device_id, dnac_url, dnac_jwt_token):
    """
    This function will return command runner output for all CLI commands in {commands} for the specified device.
    :param commands: list of CLI commands
    :param device_name: device hostname
    :param device_id: Cisco DNA Center device id
    :param dnac_url: Cisco DNA Center URL
    :param dnac_jwt_token: Cisco DNA Center token
    :return: tuple(status, payload)
    """

    # get the Cisco DNA Center task id that will execute the CLI command runner
    payload = {
        "commands": commands,
        "deviceUuids": [device_id],
        "timeout": 0
        }
    url = dnac_url + '/dna/intent/api/v1/network-device-poller/cli/read-request'
    header = {'content-type': 'application/json', 'x-auth-token': dnac_jwt_token}
    response = requests.post(url, data=json.dumps(payload), headers=header, verify=False)
    response_json = response.json()
    try:
        task_id = response_json['response']['taskId']
    except (KeyError, TypeError):
        detail = response_json.get('response', {}).get('detail', 'Unknown error while requesting command runner task')
        return 'error', detail

    # get task id status
    # wait 2 second for the command runner task to be started
    time.sleep(2)
    try:
        task_result = check_task_id_output(task_id, dnac_url, dnac_jwt_token)
    except (ValueError, TimeoutError) as error:
        return 'error', str(error)

    file_id = extract_file_id(task_result.get('progress'))
    if not file_id:
        return 'error', 'DNA Center task completed without a fileId in task progress'

    # get output from file
    time.sleep(2)  # wait for 2 seconds for the file to be ready
    file_output = get_content_file_id(file_id, dnac_url, dnac_jwt_token)
    command_responses = file_output[0]['commandResponses']
    return 'ok', command_responses


def check_task_id_output(task_id, dnac_url, dnac_jwt_token):
    """
    This function will check the status of the task with the id {task_id}.
    Loop one seconds increments until task is completed.
    :param task_id: task id
    :param dnac_jwt_token: Cisco DNA Center token
    :return: status - {SUCCESS} or {FAILURE}
    """
    url = dnac_url + '/dna/intent/api/v1/task/' + task_id
    header = {'content-type': 'application/json', 'x-auth-token': dnac_jwt_token}
    for _ in range(TASK_POLL_TIMEOUT_SECONDS):
        task_response = requests.get(url, headers=header, verify=False)
        task_json = task_response.json()
        task_output = task_json.get('response', {})

        if not isinstance(task_output, dict):
            time.sleep(1)
            continue

        progress = task_output.get('progress', '')
        file_id = extract_file_id(progress)
        if file_id:
            return task_output

        error_detail = task_output.get('failureReason') or task_output.get('errorCode')
        if error_detail:
            raise ValueError('Command runner task failed: {0}'.format(error_detail))

        # Some task progress values are plain text while work is pending.
        if isinstance(progress, str) and progress.strip().lower().startswith('error'):
            raise ValueError('Command runner task failed: {0}'.format(progress.strip()))

        time.sleep(1)

    raise TimeoutError('Timed out waiting for command runner task to produce file output')


def load_batch_request(json_path):
    """
    Load and validate the batch request file.
    :param json_path: path to JSON request file
    :return: tuple(hostnames, commands)
    :raises ValueError: if validation fails
    """
    with open(json_path, 'r') as request_file:
        request_data = json.load(request_file)

    if not isinstance(request_data, dict):
        raise ValueError('Request file must contain a top-level JSON object')

    validation_errors = []
    hostnames = request_data.get('hostnames')
    commands = request_data.get('commands')

    if not isinstance(hostnames, list):
        validation_errors.append('"hostnames" must be an array')
    if not isinstance(commands, list):
        validation_errors.append('"commands" must be an array')

    cleaned_hostnames = []
    cleaned_commands = []

    if isinstance(hostnames, list):
        for index, hostname in enumerate(hostnames):
            if not isinstance(hostname, str) or not hostname.strip():
                validation_errors.append('hostname #{0} must be a non-empty string'.format(index + 1))
                continue
            cleaned_hostnames.append(hostname.strip())

    if isinstance(commands, list):
        for index, command in enumerate(commands):
            if not isinstance(command, str) or not command.strip():
                validation_errors.append('command #{0} must be a non-empty string'.format(index + 1))
                continue
            cleaned_commands.append(command.strip())

    if not cleaned_hostnames:
        validation_errors.append('"hostnames" must include at least one valid hostname')
    if not cleaned_commands:
        validation_errors.append('"commands" must include at least one valid command')

    if len(cleaned_commands) > MAX_TOTAL_COMMANDS:
        validation_errors.append(
            'Total commands is {0}; maximum allowed is {1}'.format(
                len(cleaned_commands),
                MAX_TOTAL_COMMANDS
            )
        )

    if validation_errors:
        raise ValueError('\n'.join(validation_errors))

    return cleaned_hostnames, cleaned_commands


def print_command_runner_results(hostname, command_responses):
    """
    Print command output for one device grouped by status.
    :param hostname: device hostname
    :param command_responses: commandResponses payload from DNA Center
    :return: None
    """
    print('\nResults for device: ' + hostname)
    for status in ('SUCCESS', 'FAILURE', 'BLACKLISTED'):
        status_outputs = command_responses.get(status, {})
        if not status_outputs:
            continue
        print('\n' + status + ':')
        for command, output in status_outputs.items():
            print('\nCommand: ' + command)
            print(output)


def main(request_file_path):
    """
    This script executes one or more CLI commands for multiple devices from a JSON request file:
     - obtain the Cisco DNA Center auth token
     - retrieve the list of commands keywords supported by Cisco DNA Center
     - validate commands and device hostnames in the request file
     - execute commands per device
     - retrieve and display outputs
    :param request_file_path: path to JSON request file
    """

    dnac_url, dnac_auth = load_dnac_env_config()
    hostnames, commands = load_batch_request(request_file_path)

    # obtain the Cisco DNA Center Auth Token
    dnac_token = get_dnac_jwt_token(dnac_url, dnac_auth)

    print('\n\nApplication "command_runner.py" Run Started')

    # obtain all the supported commands
    cli_commands_list = get_legit_cli_command_runner(dnac_url, dnac_token)

    # print('\nThe list of CLI commands keywords supported by Cisco DNA Center: \n')
    # pprint(cli_commands_list)

    # validate if the desired commands are supported
    unsupported_commands = []
    for command in commands:
        cli_command_keyword = command.split(' ')[0]
        if cli_command_keyword not in cli_commands_list:
            unsupported_commands.append(command)

    if unsupported_commands:
        print('\nThe following commands are unsupported:')
        for command in unsupported_commands:
            print(' - ' + command)
        print('\nNo commands were executed.')
        return 1

    for hostname in hostnames:

        device_id = get_device_id_name(hostname, dnac_url, dnac_token)
        if not device_id:
            print('\nSkipping device "{0}" because it was not found in Cisco DNA Center inventory'.format(hostname))
            continue

        print('\nExecuting {0} command(s) on device "{1}"'.format(len(commands), hostname))
        status, payload = get_output_command_runner(commands, hostname, device_id, dnac_url, dnac_token)
        if status == 'error':
            print('\nCommand runner failed for device "{0}": {1}'.format(hostname, payload))
            continue

        print_command_runner_results(hostname, payload)

    print('\n\nEnd of Application "command_runner.py" Run\n\n')
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print('Usage: python command_runner.py <request_file.json>')
        sys.exit(1)

    try:
        sys.exit(main(sys.argv[1]))
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print('Error: ' + str(error))
        sys.exit(1)

