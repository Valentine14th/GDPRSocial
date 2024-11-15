import os
from subprocess import Popen, PIPE, STDOUT
from datetime import datetime
from time import sleep
import random
import sqlite3
import requests
import redis
from lorem_text import lorem
from tools import Task, Subtask


from django.apps import apps
from instrlib.global_vars import globals
# from instrlib.runTweet import configure_logging

class Scenario:

    login_url = "http://127.0.0.1:5000/accounts/login/"
    timeline_url = "http://127.0.0.1:5000/"
    add_message_url = "http://127.0.0.1:5000/post/twit/"
    delete_message_url = "http://127.0.0.1:5000/twit/delete/"
    set_cookiues_url = "http://127.0.0.1:5000/set-cookie-consent/"

    def __init__(self, sc, app_cmd, database, policy):
        self.sc = sc
        self.app_cmd = app_cmd
        self.database = database
        self.user_sessions = []
        self.count = -1
        self.policy = policy
        self.log_filename = None



    def generate_random_message(self, users):
        author = random.choice(users)[0]
        text = lorem.paragraph()
        date = int(round(datetime.now().timestamp()))
        if len(text) > 140:
            text = text[:137] + '...'
        return f'("{text}", "{date}", "{date}", "{author}", "{date}", "{date}")'
        
    def initialize(self, config):
        """Function to be executed before running the measurements"""
        self.u, self.n = config
        pref = f'minitwit.initialize (sc={self.sc}, u={self.u}, n={self.n})'
        
        
        with Task(pref, 'Initializing database', cplx=True) as task:
            # print(f"sysyem path {sys.path}")
            with Subtask('getting user and tweet model', task):
                db = sqlite3.connect(self.database)
                cur = db.cursor()
                users = cur.execute("SELECT id FROM auth_user").fetchall()
                messages = cur.execute("SELECT id FROM twitt_twit").fetchall()
                # print(f"users {users} messages {messages}")
            if len(users) > self.u:
                with Subtask(f'Deleting {len(users)-self.u} users', task):
                    cur.execute(f"DELETE FROM auth_user ORDER BY id DESC LIMIT {len(users)-self.u}")
                    users = cur.execute("SELECT id FROM auth_user").fetchall()
                    assert(len(users) == self.u)

            elif len(users) < self.u:
                with Subtask(f'Adding {self.u-len(users)} users', task):
                    to_insert = [f'("user{i}", "user{i}@mail.com", "' + "pbkdf2_sha256$12000$iV0sZ7R8KrVJ$xcIuLw2+ucijlFbCtpRFIy3DxlIANgGjZxJP1pa4kVo=" + '", "0", "0", "firstname", "lastname", "1", "2023-01-01 00:00:00.000000")'
                                for i in range(len(users), self.u)]
                    cur.execute(f"INSERT INTO auth_user (username, email, password, is_superuser, is_staff, first_name, last_name, is_active, date_joined) VALUES {','.join(to_insert)}")
                    users = cur.execute("SELECT username FROM auth_user").fetchall()
                    assert(len(users) == self.u)

            if len(messages) > self.n:
                with Subtask(f'Deleting {len(messages)-self.n} messages', task):
                    cur.execute(f"DELETE FROM twitt_twit ORDER BY id DESC LIMIT {len(messages)-self.n}")
                    messages = cur.execute("SELECT id FROM twitt_twit").fetchall()
                    # print(messages)
                    assert(len(messages) == self.n)
                    
            elif len(messages) < self.n:
                with Subtask(f'Adding {self.n-len(messages)} messages', task):
                    # print("inside of adding m")
                    to_insert = [self.generate_random_message(users) for _ in range(len(messages), self.n)]

                    # print(to_insert)
                    cur.execute(f"INSERT INTO twitt_twit (content, posted_on, updated_on, author_id, created_at, lastmodified_at) VALUES {','.join(to_insert)}")
                    messages = cur.execute("SELECT id FROM twitt_twit").fetchall()
                    assert(len(messages) == self.n)
            
            with Subtask('Committing and closing database', task):
                cur.close()
                db.commit()
                db.close()
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        log_filename = f'logs/multi_runs/{self.policy}/{timestamp}_{self.sc}_{self.policy}.log'
        self.log_filename = log_filename
        self.start_process()
    def start_process(self):  
        pref = f'minitwit.initialize (sc={self.sc}, u={self.u}, n={self.n})'
        with Task(pref, 'Starting Minitwit Django application'):
            with open(self.log_filename, 'a') as log_file:
                try:
                    self.proc = Popen(self.app_cmd, stdin=PIPE,  stdout=log_file, stderr=STDOUT, text=True)
                    print("Subprocess created")
                    sleep(5)
                except Exception as e:
                    print(f"An error occurred: {e}")
                    return None

       
        with Task (pref, 'logging in as users') as task:
            self.user_sessions = []
            for i in range(self.u):
                self.count = i+1
                session = requests.Session()
                r = session.get(self.login_url)
                csrf_token = session.cookies.get('csrftoken')
                login_data = {
                    "username": f"user{i}",
                    "password": "password",
                    "csrfmiddlewaretoken": csrf_token
                }
                r = session.post(self.login_url, data=login_data)
                assert(r.ok)
                self.user_sessions.append(session)

    def continue_(self):
        """Function to be executed between two instances of the same measurement"""
        pass


    def run(self):
        """Function performing the measurement"""
        if self.sc == 'add_message':
            with Task('minitwit.run', 'Measurement for scenario "Add message"'):
                time_list = []
                if not self.is_process_running():
                    print("Django server process has terminated")
                    return None
                try:
                    for i in range(self.u):

                        csrf_token = self.user_sessions[i].cookies.get('csrftoken')
                        txt = lorem.paragraph()
                        if len(txt) > 140:
                            txt = txt[:137] + '...'
                        data = {
                            "content": txt,
                            "csrfmiddlewaretoken": csrf_token
                        }
                        
                        r = self.user_sessions[i].post(self.add_message_url, data=data)
                        
                        t = r.elapsed.total_seconds()
                        time_list.append(t)
                except requests.exceptions.RequestException as e:
                    print(f"An error occurred while adding a message: {e}")
                return {'sc': self.sc, 'u': self.u, 'n': self.n, 't': time_list}

        elif self.sc =='timeline':
            with Task('django.run', 'Measurement for scenario "Timeline"'):
                if not self.is_process_running():
                    print("Django server process has terminated")
                    return None
                time_list = []

                try:
                    for i in range(self.u):
                        r = self.user_sessions[i].get(self.timeline_url)
                        assert(r.ok)
                        t = r.elapsed.total_seconds()
                        time_list.append(t)
                except requests.exceptions.RequestException as e:
                    print(f"An error occurred while loading the timeline: {e}")
                return {'sc': self.sc, 'u': self.u, 'n': self.n,  't': time_list}

        elif self.sc == 'delete':
            with Task('django.run', 'Measurement for scenario deleting message'):
                if not self.is_process_running():
                    print("Django server process has terminated")
                    return None
                time_list = []

                try:
                    for i in range(self.u):
                        # print(f"i {i}")
                        db = sqlite3.connect(self.database)
                        cur = db.cursor()
                        txt = lorem.paragraph()
                        if len(txt) > 140:
                            txt = txt[:137] + '...'
                        date = int(round(datetime.now().timestamp()))
                        author = f"user{i}"
                        to_insert = f'("{txt}", "{date}", "{date}", "{author}", "{date}", "{date}")'
                        cur.execute(f"INSERT INTO twitt_twit (content, posted_on, updated_on, author_id, created_at, lastmodified_at) VALUES {to_insert}")
                        cur.close()
                        db.commit()
                        db.close()
                        db = sqlite3.connect(self.database)
                        cur = db.cursor()
                        cur.execute("SELECT id FROM twitt_twit WHERE author_id = ? ORDER BY id DESC LIMIT 1", (author,))                    
                        result = cur.fetchone()
                        cur.close()
                        if result:
                            twit_pk = result[0]
                            delete_url = self.delete_message_url + f"{twit_pk}/" 
                            r = self.user_sessions[i].get(delete_url)
                            csrf_token = self.user_sessions[i].cookies.get('csrftoken')
                            t = r.elapsed.total_seconds()
                            time_list.append(t)

                    sleep(5)

                    return {'sc': self.sc, 'u': self.u, 'n': self.n,  't': time_list}

                except requests.exceptions.RequestException as e:
                    print(f"An error occurred while adding a message: {e}")
        elif self.sc == 'consent_timeline':
            with Task('django.run', 'Measurement for scenario rejecting cookies'):
                if not self.is_process_running():
                    print("Django server process has terminated")
                    return None
                time_list = []

                try:
                    for i in range(self.u):
                        csrf_token = self.user_sessions[i].cookies.get('csrftoken')
                        data = {
                            "accept": 'true',
                            "csrfmiddlewaretoken": csrf_token
                        }
                        r = self.user_sessions[i].post(self.set_cookiues_url, data=data)
                        r = self.user_sessions[i].get(self.timeline_url)
                        t = r.elapsed.total_seconds()
                        time_list.append(t)

                    return {'sc': self.sc, 'u': self.u, 'n': self.n,  't': time_list}

                except requests.exceptions.RequestException as e:
                    print(f"An error occurred while adding a message: {e}")
        
    def finalize(self):
        """Function to be executed after performing the measurements"""
        with Task('minitwit.finalize', 'Killing Minitwit Django application'):
            self.proc.kill()
            
            
    def is_process_running(self):
        return self.proc.poll() is None
from django.conf import settings
from django.db import connection

class Application:
    #----------------------------------------------------------------------------------#
    # used to run oprignial mini_twitt
    # app_cmd  = ["python3", "/miniTitter_case_study/benchmark/privacy_testsuite/baseline/minitwit_django_adapted/manage.py", "runserver", "0.0.0.0:5000", "--noreload"]
    # database = "/miniTitter_case_study/benchmark/privacy_testsuite/baseline/minitwit_django_adapted/db.sqlite3"

    #----------------------------------------------------------------------------------#

    app_cmd =  ["python3", "manage.py", "runserver", "0.0.0.0:5000", "--noreload"]
    database = "db.sqlite3"

    def start(self, policy, signature, exe):
        """Function to be executed before running any scenarios"""
        with Task('minitwit.start', 'Starting evaluation') as task:
            if policy == 'uninstrumented':
                self.database = "case_study/benchmark/privacy_testsuite/baseline/minitwit_django_adapted/db.sqlite3"

            with Subtask('Opening database', task):
                db = sqlite3.connect(self.database)
                cur = db.cursor()
                
            with Subtask('Cleaning database', task):
                cur.execute(f"DELETE FROM auth_user WHERE 1=1")
                cur.execute(f"DELETE FROM twitt_twit WHERE 1=1")
                cur.execute("DELETE FROM sqlite_sequence WHERE name IN ('auth_user', 'twitt_twit')")
                
            with Subtask('Committing and closing database', task):
                cur.close()
                db.commit()
                db.close()
                
            with Subtask('Cleaning redis database', task):
                r = redis.StrictRedis(host='localhost', port=6379, db=0)
                r.flushdb()
                db_size = r.dbsize()
                print(f"Database size: {db_size}")

    def stop(self):
        """Function to be executed after running all scenarios"""
        with Task('minitwit.stop', 'Stopping evaluation'):
            pass
    def scenarios(self, policy, signature, exe):
        """Return the list of available scenarios"""
        with Task('minitwit.scenarios', 'Computing scenarios'):
            if policy == 'uninstrumented':
                self.app_cmd  = ["python3", "case_study/benchmark/privacy_testsuite/baseline/minitwit_django_adapted/manage.py", "runserver", "0.0.0.0:5000", "--noreload"]
            if policy != 'uninstrumented':
                # self.app_cmd = self.app_cmd + [f'-policy={policy}']
                self.app_cmd = self.app_cmd + [f'-exe={exe}'] + [f'-sig={signature}'] +[f'-formula={policy}']

            # if policy == 'trivial':
            if policy == 'examples/trivial.mfotl':
                policy = policy.split('/')[1].split('.')[0]
                scenarios = [
                            Scenario('add_message', self.app_cmd, self.database, policy),
                            Scenario('timeline', self.app_cmd, self.database, policy),
                            Scenario('delete', self.app_cmd, self.database, policy),
                            Scenario('consent_timeline', self.app_cmd, self.database, policy),
                            ]
            elif policy == 'examples/deletion.mfotl':
                policy = policy.split('/')[1].split('.')[0]
                scenarios = [
                            Scenario('delete', self.app_cmd, self.database, policy),
                            ]
            elif policy == 'examples/consent.mfotl':
                policy = policy.split('/')[1].split('.')[0]

                scenarios = [
                            Scenario('timeline', self.app_cmd, self.database, policy),
                            Scenario('consent_timeline', self.app_cmd, self.database, policy),
                            ]
            else:
                scenarios = [
                            Scenario('add_message', self.app_cmd, self.database, policy),
                            Scenario('timeline', self.app_cmd, self.database, policy),
                            Scenario('delete', self.app_cmd, self.database, policy),
                            Scenario('consent_timeline', self.app_cmd, self.database, policy),
                            ]
        return scenarios

    def configurations(self):
        """Return the list of available parameter configurations"""
        with Task('minitwit.configurations', 'Computing configurations'):
            # u: number of users
            # N_u = 5
            # N_u = 1
            # us = [4**i for i in range(0, N_u+1)] #i.e. [1,4,16,64,256,1024]
            N_n = 5 
            ns = [10**i*N_n for i in range (1, 7)] 
            # n: number of messages
            # N_n = 5
            N_u = 5
            us = [5,10,100,500] # add points: 5000, 100000(?)
            # configs = us x ns
            configs = list(zip(us, ns))
            print(configs)

        return configs
    
    def dep_vars(self):
        """Return the list of the dependent vars in the results"""
        return ["t"]

    def indep_vars(self):
        """Return the list of the independent vars in the results"""
        return ["sc", "u", "n"]
