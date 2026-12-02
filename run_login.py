"""Step 9 - traffic officer login:   python run_login.py
Sign in or create an officer account. Accounts are saved in the database with hashed passwords (FR9).
Default account: officer / irem-demo
"""
from getpass import getpass

import config
from database import Database, validate_sign_up


def sign_in(db):
    username = input("User ID: ").strip()
    password = getpass("Password: ")                      # the password is not shown while typing
    officer = db.checkLogin(username, password)
    if officer:
        db.logAction(officer["officerID"], "LOGIN")
        print(f"Welcome {officer['username']} - login successful.")
    else:
        print("Incorrect user ID or password.")


def sign_up(db):
    username = input("New user ID: ").strip()
    email = input("Email: ").strip()
    password = getpass("Password (at least 6 characters): ")
    confirm = getpass("Confirm password: ")
    problem = validate_sign_up(username, email, password, confirm)      # invalid input check
    if problem:
        print(problem)
    elif db.addOfficer(username, password, email):
        print("Account created - you can sign in now.")
    else:
        print("This user ID already exists - choose another one or sign in.")


def main():
    db = Database(config.DB_FILE)
    while True:
        choice = input("\n1) Sign in   2) Create account   3) Quit\nChoose: ").strip()
        if choice == "1":
            sign_in(db)
        elif choice == "2":
            sign_up(db)
        elif choice == "3":
            break
        else:
            print("Please choose 1, 2 or 3.")


if __name__ == "__main__":
    main()
