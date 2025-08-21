import subprocess
import os
import re
import requests
import time
from src.command_queue import command_queue
from src.logger import Logger


def create_abs_path(path):
    """Tranform from local to absolute path.

    Receive the PATH from the configuration file and make it absolute.
    """
    if path[0] == '~':
        abs_path = os.environ['HOME'] + path[1:]
    else:
        abs_path = path
    return abs_path


def check_connection(url):
    """Check the connection.

    Take the url specified in the configuration file and test if there is a conection with it.
    """
    log = Logger()
    try:
        requests.get(url)
        return True
    except (requests.exceptions.HTTPError, requests.exceptions.ConnectionError):
        log.Message('Missing connection.')
        return False
    except (requests.exceptions.MissingSchema, requests.exceptions.InvalidURL):
        log.Error("Invalid url.")
        return False
    except:
        log.Error("Undefined error.")
        return False


class state_machine():

    """State machine class.

    This class the different stated the code will run throught during the execution.
    """

    configuration = {}
    connection_url = "https://www.google.com"
    command_queue = ''

    def __init__(self, configuration):
        self.configuration = configuration
        self.current_state = ''
        self.log = Logger()
        self.next_state = 'config'
        pass

    def run(self):
        """Core of the class.

        This function is the starting point of the state machine.
        """
        running = True
        while running:
            match self.next_state:
                case 'config':
                    self.current_state = 'config'
                    running = self.__state_config()
                case 'unconnected':
                    self.current_state = 'unconnected'
                    running = self.__state_unconnected()
                case 'initialize':
                    self.current_state = 'initialize'
                    running = self.__state_initialize()
                case 'listen_directories':
                    self.current_state = 'listen_directories'
                    running = self.__state_listen_directories()
                case _:
                    self.current_state = ''
                    self.log.Error("Uknown requested state.")
                    pass

        self.log.Message("Machine terminated.")

    def __state_config(self):
        self.log.Message("Starting state machine configuration.")
        # try:
        #     with open("configuration.json", mode="r") as file:
        #         self.configuration = json.load(file)
        # except OSError:
        #     self.log.Error("Could not open/read the file: nome file")
        #     return False

        if "files" in self.configuration.keys():
            for key, val in self.configuration['files'].items():
                path = create_abs_path(val)
                self.configuration['files'][key] = path
                if not os.path.isdir(path):
                    os.mkdir(path)
        else:
            self.log.Error("Missing field [files] inside the configuration file.")
            return False

        # Create the or erase the log_file
        if "options" not in self.configuration.keys():
            self.log.Error("Missing field [options] inside the configuration file.")
            return False

        # if self.configuration["options"]["log_file"] != '':
            # os.makedirs(os.path.dirname(self.configuration["options"]["log_file"]), exist_ok=True)
            # open(self.configuration["options"]["log_file"], 'w+').close()
            # self.has_log_file = True  # TROVA UN MODO MIGLIORE COSI E BRUTTO

        # Test if there is connection
        if "test_connection" in self.configuration["options"].keys():
            self.connection_url = self.configuration["options"]["test_connection"]

        self.log.Message("Check connection...")
        if check_connection(self.connection_url):
            self.log.Message("Machine configured.")
            self.next_state = 'initialize'
        else:
            self.log.Error("Missing connection.")
            self.next_state = 'unconnected'

        return True

    def __state_unconnected(self):

        connection_flag = False
        while not connection_flag:
            time.sleep(60)
            self.log.Message("Check connection...")
            connection_flag = check_connection(self.connection_url)

        self.next_state = 'initialize'
        return True

    def __state_initialize(self):

        self.log.Message("Starting initialization...")
        # Initial sync
        sync_command_start = ["rclone", "bisync"]
        sync_command_end = ["--create-empty-src-dirs", "--slow-hash-sync-only", "--resilient", "-MvP", "--resync", "--resync-mode", 'newer', '--max-lock', '2m', '--resilient']
        if self.log.run_on_file:
            sync_command_end.append('--log-file')
            sync_command_end.append(self.log.log_file)

        sync_command_list = []
        for key, val in self.configuration['files'].items():
            sync_command = []
            sync_command = [] + sync_command_start
            sync_command.append(key)
            sync_command.append(val)
            sync_command = sync_command + sync_command_end
            if self.log.run_on_file:
                sync_command_list.append(subprocess.Popen(sync_command, stdout=subprocess.PIPE, stderr=subprocess.PIPE))
            else:
                sync_command_list.append(subprocess.Popen(sync_command, stdout=None, stderr=None))

        for comm in sync_command_list:
            comm.wait()

        # check if return correctly
        if comm.returncode == 0:
            self.log.Message('No errors returned by bisync.')
        elif comm.reurncode == 1:
            self.log.Message("Non critical fail occured. Continuing...")
        else:
            self.log.Error("Machine failed to initialize.")
            return False

        self.next_state = 'listen_directories'
        self.log.Message("Machine initialized.")
        return True

    def __state_listen_directories(self):
        self.command_queue = command_queue()
        self.command_queue.time = self.configuration["options"]["time"]

        file_listener_command = ["inotifywait", "-rqm",
                                 "-e", "MODIFY", "-e", "CREATE", "-e", "MOVE", "-e", "DELETE",
                                 "--format", '%e %w %f']

        file_listener_command.append("--exclude")
        file_listener_command.append(self.configuration["options"]["filter"])

        for remote, local in self.configuration['files'].items():
            file_listener_command.append(local)

        proc = subprocess.Popen(file_listener_command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.log.Message("Listening to directories...")
        try:
            while True:

                output = proc.stdout.readline()
                if output == b'' and proc.poll() is not None:
                    self.log.Error("Process stopped unexpectedly.")
                    for line in proc.stderr.readlines():
                        self.log.Error(line.decode().strip())
                    return False
                if output:

                    a_out = output.decode().strip().split()
                    if len(a_out) < 2:
                        self.log.Error("Error in event size: ", a_out)
                        self.log.Message("Continuing execution.")
                    else:
                        # file = a_out[1] + a_out[2]
                        file = ""
                        for i in range(1, len(a_out)):
                            if i > 2:
                                file = file + " "  # Not very beatiful design, but names with spaces are splitted in multiple values
                            file = file + a_out[i]

                        prov = ""
                        for i in range(1, len(a_out) - 1):
                            prov = prov + a_out[i]

                        match a_out[0]:
                            case "MOVE_FROM":  # The file is moved from this position so does not exist anymore. how handle?
                                # destroy the file on the destination.
                                pass
                            case "CREATE,ISDIR":
                                pass
                            case "DELETE,ISDIR":
                                pass
                            case "DELETE":
                                pass
                            case _:
                                for remote, local in self.configuration["files"].items():
                                    pattern = re.compile('^' + local)
                                    if pattern.match(file):
                                        target = remote + prov[len(local):]  # TODO add a check to see if it finish with /
                                        # self.command_queue.add_element(file, ["echo", "Timer is expired, src " + file + " remote: ", target])
                                        self.command_queue.add_element(file, ["rclone", "sync", file, target, "--protondrive-replace-existing-draft=true"])

        except KeyboardInterrupt:
            self.log.Message("Interrupt received. Closing...")
            proc.kill()
            self.command_queue.kill_queue()
            return False
