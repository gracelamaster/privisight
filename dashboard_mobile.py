# Email compatible dashboard engine
# Instead of printing menus and calling input(),
# this file returns menu text and processes email replies.

import sqlite3

DB_PATH = "data/faces.db"

def get_connection():

	return sqlite3.connect(
		DB_PATH
	)

#----MENU BUILDERS----
def build_main_menu():

	return """
PRIVISIGHT DASHBOARD

1. Manage People
2. Manage Events
3. System Status
4. Exit

> Selection:
"""

def build_people_menu():

	conn = get_connection()
	cursor = conn.cursor()

	cursor.execute(
		"""
		SELECT
			PersonID,
			Name
		FROM People
		ORDER BY PersonID
		"""
	)

	rows = cursor.fetchall()

	conn.close()

	message = "\nMANAGE PEOPLE\n"
	message +="---------------\n"

	if len(rows) ==0:
		message += "\nNo People Found\n"
	else:
		for row in rows:
			message += (
				f"{row[0]}: "
				f"{row[1]}\n"
			)
	message += """
1. View Event
2. Delete Event
3. Back

>Selection:
"""
	return message

def build_status_menu():
	conn = get_connection()
	cursor = conn.cursor()
	tables = [
		"People",
		"FaceEncodings",
		"Detections",
		"Events"
	]
	message = "\nSYSTEM STATUS\n"
	message += "-------------------\n"

	for table in tables:
		try:
			cursor.execute(
				f"""
				SELECT COUNT(*)
				FROM {table}
				"""
			)
			count = (
				cursor.fetchone()[0]
			)
			message += (
				f"{table}:"
				f"{count}\n"
			)
		except:
			message =+ (
				f"{table}:"
				f"Unavailable\n"
			)
		conn.close()
		return message

#------Command Processor ---------

def process_command(
	current_state,
	command
):

	command = (
		command.strip()
	)

	if current_state == "MAIN":
		if command =="1":
			return (
				"PEOPLE",
				build_people_menu()
			)
		elif command == "2":
			return (
				"EVENTS",
				build_events_menu()
			)
		elif command == "3":
			return (
				"STATUS",
				build_status_menu()
			)
		elif command == "4":
			return (
				"EXIT",
				"Session ended."
			)
		else:
			return (
				"MAIN",
				build_main_menu()
			)
	elif current_state == "PEOPLE":
		if command =="4":
			return (
				"MAIN",
				build_main_menu()
			)
		return (
			"PEOPLE",
			build_people_menu()
		)
	elif current_state == "EVENTS":
		if command =="3":
			return (
				"MAIN",
				build_main_menu()
			)
		return (
			"EVENTS",
			build_events_menu()
		)

	elif current_state == "STATUS":
		return(
			"MAIN",
			build_main_menu()
		)
	return(
		"MAIN",
		build_main_menu()
	)
