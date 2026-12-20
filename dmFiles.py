#####################################################################################################
##
##      dmFiles.py - part of duplicatemanager, a script for comicrack
##
##      Decisions about the comics' files: which ones are missing, and what name a
##      file gets in the dump folder. Plain Python (no .NET imports; callers pass
##      in File.Exists), so tests can run it outside ComicRack.
##
######################################################################################################

FILELESS = 'Fileless'    # what dmBookWrapper gives as the name and path of a fileless book


def drop_missing(groups, path_index, exists, regroup):
    '''Takes the comics whose file is gone out of the groups.

    The library still holds such a comic's size and page count, so the rules
    could keep it and move the copy that does exist. What is left of a group is
    grouped again, since the missing comic may have been the only link between
    the others. Fileless comics stay: the rules handle them.
    Returns (groups, missing), where missing pairs each missing comic with the
    copies of it that exist (none when every copy is gone).'''
    result = []
    missing = []
    for group in groups:
        gone = [c for c in group if c[path_index] != FILELESS and not exists(c[path_index])]
        if gone:
            present = [c for c in group if c not in gone]
            missing.extend([(c, present) for c in gone])
            result.extend(regroup(present))
        else:
            result.append(group)
    return result, missing


def free_name(name, taken):
    '''name, or "name (2).cbz", "name (3).cbz", ... when taken(name) says it is in use.'''
    dot = name.rfind('.')
    if dot <= 0:
        dot = len(name)
    candidate = name
    n = 2
    while taken(candidate):
        candidate = name[:dot] + ' (' + str(n) + ')' + name[dot:]
        n += 1
    return candidate
