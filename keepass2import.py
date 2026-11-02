#! /usr/bin/env python3

import getopt, sys
from subprocess import Popen, PIPE
from xml.etree import ElementTree


def pass_import_entry(path, data):
    """import new password entry to password-store using pass insert command"""
    proc = Popen(["pass", "insert", "--multiline", path], stdin=PIPE, stdout=PIPE)
    proc.communicate(data.encode("utf8"))
    proc.wait()


def get_value(elements, node_text):
    for element in elements:
        for child in element.findall("Key"):
            if child.text == node_text:
                return element.find("Value").text
    return ""


def path_for(element, path=""):
    """generate path name from elements title and current path"""
    if element.tag == "Entry":
        title = get_value(element.findall("String"), "Title")
    elif element.tag == "Group":
        title = element.find("Name").text
    else:
        title = ""

    if path == "":
        return title
    else:
        return "/".join([path, title])


def password_data(element, path=""):
    """return password data and additional info if available from password entry element."""
    data = ""
    password = get_value(element.findall("String"), "Password")
    if password is not None:
        data = password + "\n"
    else:
        print("[WARN] No password: %s" % path_for(element, path))

    username = get_value(element, "UserName")
    url = get_value(element, "URL")
    notes = get_value(element, "Notes")
    data = "%suser: %s\n" % (data, username)
    data = "%surl: %s\n" % (data, url)
    data = "%s%s\n" % (data, notes)
    return data


def import_entry(entries, element, path=""):
    element_path = path_for(element, path)
    if element_path in entries:
        existing_data = entries[element_path]
        data = existing_data
    else:
        data = password_data(element, path)
    entries[element_path] = data


def import_group(entries, element, path=""):
    """import all entries and sub-groups from given group"""
    npath = path_for(element, path)
    for group in element.findall("Group"):
        import_group(entries, group, npath)
    for entry in element.findall("Entry"):
        import_entry(entries, entry, npath)


def import_passwords(xml_file, root_path=None):
    """parse given keepass2 xml file and import password groups from it"""
    print("[>>>>] Importing passwords from file %s" % xml_file)
    print("[INFO] Root path: %s" % root_path)
    entries = dict()
    with open(xml_file, "rb") as xml:
        text = xml.read()
        xml_tree = ElementTree.XML(text)
        root = xml_tree.find("Root")
        root_group = root.find("Group")
        import_group(entries, root_group, "")
        if root_path is None:
            root_path = root_group.find("Name").text
        groups = root_group.findall("Group")
        for group in groups:
            import_group(entries, group, root_path)
        password_count = 0
        for path, data in sorted(entries.items()):
            print("[>>>>] Importing %s ... " % path, end="", flush=True)
            pass_import_entry(path, data)
            print("OK")
            password_count += 1

        print("[ OK ] Done. Imported %i passwords." % password_count)


def usage():
    """print usage"""
    print("Usage: %s -f XML_FILE" % (sys.argv[0]))
    print("Optional:")
    print(
        ' -r ROOT_PATH    Different root path to use than the one in xml file, use "" for none'
    )


def main(argv):
    try:
        opts, args = getopt.gnu_getopt(argv, "f:r:")
    except getopt.GetoptError as err:
        print(str(err))
        usage()
        sys.exit(2)

    xml_file = None
    root_path = None

    for opt, arg in opts:
        if opt == "-f":
            xml_file = arg
        if opt == "-r":
            root_path = arg

    if xml_file is not None:
        import_passwords(xml_file, root_path)
    else:
        usage()
        sys.exit(2)


if __name__ == "__main__":
    main(sys.argv[1:])
