#####################################################################################################
##
##      duplicatesmanager.py - a script for comicrack
##
##      Author: perezmu, pescuma
##
##      Copyleft perezmu 2011. 
##
##        Detailed credits: "https://github.com/frcooper/comicrack-duplicates-manager/blob/main/docs/FellowCredits.md"
##
######################################################################################################



#########
#
#    Import section

import sys
import dmTraceback as traceback  # the stdlib module, vendored: CE's IronPython has none
import re
import clr
import System
import System.IO
from System.IO import Path, Directory, File, FileInfo, StreamWriter
from System.Text import UTF8Encoding

clr.AddReference("System.Windows.Forms")
from System.Windows.Forms import DialogResult, MessageBox, MessageBoxButtons, MessageBoxIcon


from itertools import groupby
from dmFiles import drop_missing, free_name
from dmGrouping import find_dupe_groups
from dmPaths import dupes_directory
from dmBookWrapper import *
from utilsbycory import cleanupseries
from processfunctions import *
from dmParser import *
from utilsbycory import *

from constants import *


#
#
##########

  
##'''---------------------------------------------------------'''


class Utf8Log(object):
    '''A UTF-8 text file with the write/flush/close calls the script uses.

    ComicRack ships IronPython without its standard library, so the codecs
    and io modules can't be imported; .NET's StreamWriter does the encoding.'''

    def __init__(self, path):
        self._writer = StreamWriter(path, False, UTF8Encoding(False))

    def write(self, text):
        self._writer.Write(text)

    def flush(self):
        self._writer.Flush()

    def close(self):
        self._writer.Close()


############
#
#   MAIN FUNCTION


#@Name DuplicatesManager
#@Hook Books
#@Image duplicatesmanager.png

def DuplicatesManager(books):

    ########################################
    #
    # Starting log file
    #
    
    copied = CopyOldRulesFile()

    # The rules file can set the dump folder, and the log goes there.
    dupesdirectory = DupesDirectory()
    if not Directory.Exists(dupesdirectory):
        try:
            Directory.CreateDirectory(dupesdirectory)
        except Exception, ex:
            MessageBox.Show('ERROR: '+ str(ex), "ERROR creating dump directory" + dupesdirectory, MessageBoxButtons.OK, MessageBoxIcon.Exclamation)
            return
    
    # UTF-8, so series and file names that aren't ASCII can be logged.
    logpath = Path.Combine(dupesdirectory, "logfile.log")
    KeepOldLog(logpath)
    logfile = Utf8Log(logpath)
    logfile.write('COMICRACK DUPLICATES MANAGER V '+VERSION+'\n\n')
    if copied:
        logfile.write(copied)
    logfile.write('Dump directory: ' + dupesdirectory + '\n\n')
    ''' Logfile initialized '''
    
    #
    #
    #########################################
    
    try:
        ProcessDuplicates(books, logfile, dupesdirectory)
    
    except Exception, ex:
        logfile.write('\n\nSTOPPED PROCESSING BECAUSE OF EXCEPTION:\n')
        traceback.print_exc(None, logfile, False)
        raise ex
        
    finally:
        logfile.close()



def KeepOldLog(logpath):
    '''Moves the last run's log to the logs folder next to it, named after when it ended.'''
    if not File.Exists(logpath):
        return
    logs = Path.Combine(Path.GetDirectoryName(logpath), 'logs')
    Directory.CreateDirectory(logs)
    name = 'logfile ' + File.GetLastWriteTime(logpath).ToString('yyyy-MM-dd HHmmss') + '.log'
    File.Move(logpath, Path.Combine(logs, free_name(name, lambda n: File.Exists(Path.Combine(logs, n)))))


def CopyOldRulesFile():
    '''Rules files from older versions sit in the plugin folder: copy one out the
    first time, so uninstalling or reinstalling the plugin can't delete it.
    Returns a line for the log, or None.'''
    if File.Exists(RULESFILE) or not File.Exists(OLDRULESFILE):
        return None
    Directory.CreateDirectory(RULESDIRECTORY)
    File.Copy(OLDRULESFILE, RULESFILE)
    return 'Copied the rules file from ' + OLDRULESFILE + ' to ' + RULESFILE + '\n\n'


def DupesDirectory():
    '''DUPESDIRECTORY from the rules file ("@ DUPESDIRECTORY <path>"), else constants.py.'''
    if not File.Exists(RULESFILE):
        return DUPESDIRECTORY
    return dupes_directory(list(File.ReadAllLines(RULESFILE)), DUPESDIRECTORY)


def ProcessDuplicates(books, logfile, dupesdirectory):
    
    #########################################
    #
    # Getting comics info
        
    comiclist = []
    for book in books:
        
        b = dmBookWrapper(book)
        # re.sub(r'^0+','',b.Number) -> removes leading 0's
        series = b.Series
        if b.Volume:
            series += ' Vol.' + b.Volume
        series += ' ' + b.Format
        comiclist.append((cleanupseries(series),re.sub(r'^0+','',b.Number),b.Volume,b.FileName,b.PageCount,b.FileSize/1048576.0,b.ID,b.CVDB_ID,b.FilePath,book.Tags,book.Notes,b.FileFormat,b.ScanInformation,book))

    logfile.write('Parsing '+str(len(comiclist))+ ' ecomics\n')

   
    #
    #
    ########################################

    #########################################
    #
    # Setting intial options values

    options = {"movefiles":MOVEFILES,
               "removefromlib":REMOVEFROMLIB,
               "updateinfo":UPDATEINFO,
               "verbose":VERBOSE,
               "debug":DEBUG,
               "sizemargin":SIZEMARGIN,
               "coverpages":COVERPAGES,
               "c2c_noads_gap":C2C_NOADS_GAP,
               "summary":SUMMARY,
               "dupesdirectory":dupesdirectory}
                   
    ########################################
    #
    # Main Loop
    #

    try:
     
        ###########################################
        #
        # Load rules file
                
        rules = LoadRules(logfile, options)

        #
        ############################################

        
        
        ############################################
        #
        # Massage comics to get a list of dupes groups
        
        logfile.write('============= Begining dupes identification ==================================\n\n')
        logfile.write('Parsing '+str(len(comiclist))+ ' ecomics\n')

        # Same ComicVine id, or same series and number (see dmGrouping.py)
        dupe_groups = find_dupe_groups(comiclist, SERIES, NUMBER, CVDB_ID)

        # Comics whose file is gone must not compete with the copies that exist
        dupe_groups, missing = drop_missing(dupe_groups, FILEPATH, File.Exists,
                                            lambda comics: find_dupe_groups(comics, SERIES, NUMBER, CVDB_ID))
        missing_report = ''
        if missing:
            logfile.write('\n============= Comics whose file is missing ===================================\n\n')
            removed = removemissing(options, ComicRack, missing, logfile)
            missing_report = (str(len(missing))+' comics have a missing file: '+str(removed)+' removed from the library, '
                              +str(len(missing)-removed)+' kept\n')
            logfile.write('\n'+missing_report+'\n')

        logfile.write('Found '+str(len(dupe_groups)) +' groups of dupes, with a total of '+ str(sum(len(g) for g in dupe_groups))+ ' ecomics.\n')
        if options["verbose"]:
                for group in dupe_groups:
                        logfile.write('\t'+group[0][SERIES]+' #'+group[0][NUMBER]+'\n')
                        for comic in group:
                                logfile.write('\t\t'+comic[FILENAME]+'\n')

        logfile.write('\n============= End of dupes identification=====================================\n\n\n\n')
        logfile.write('============= Beginning dupes processing =====================================\n\n')
        
        #
        ##########################################################
        
        #
        #      Exception handling
        #

    except NoRulesFileException, ex:
        MessageBox.Show('ERROR: '+ str(ex), "ERROR in Rules File", MessageBoxButtons.OK, MessageBoxIcon.Exclamation)
        logfile.write('\n\nERROR in Rules File:\n')
        traceback.print_exc(None, logfile, False)
        return
        
        
    ###################### processing ########################################
    
    movedcomics = 0
    
    new_groups = []
    
    # fix for issue 4 - if there are no dupes, end gracefully
    if len(dupe_groups) == 0:
        if options["summary"]:
            MessageBox.Show('Script execution completed: No duplicates found in the comics selected', 'Success', MessageBoxButtons.OK, MessageBoxIcon.Information)
        logfile.write('\n\n\n\ ########################################################### \n\n\n')
        logfile.write('Script execution completed: No duplicates found in the comics selected')
        
        del dupe_groups
        del new_groups
        return
    
    for group in dupe_groups:
        
        t_group = group[:]

        logfile.write('\n= PROCESSING GROUP_____\n')
        logfile.write('= '+ t_group[0][SERIES] + ' #'+ToString(t_group[0][NUMBER])+'\n')
        
        i_rules = 0
        
        while (len(t_group)> 1) and (i_rules < len(rules)):
            t_rule = rules[i_rules][:]
            
            line = t_rule[0]
            t_rule = t_rule[1:]
            
            logfile.write('\n_________________  ')
            logfile.write(line)
            logfile.write('  _________________\n')
            logfile.flush()
            
            if options["debug"]:
                logfile.write('  ' + str(t_rule) + '\n')
            
            t_rule.append(t_group[:])
            t_rule.append(logfile)
            t_rule.insert(1,ComicRack)
            t_rule.insert(1,options)
            
            t_group = globals()[t_rule[0]](*t_rule[1:])     ### this is the trick to call a function using a string with its name
            
            i_rules = i_rules+1
        
        new_groups.append(t_group)

    
    dupe_groups = new_groups[:]
    
    remain_comics = len(reduce(list.__add__, new_groups))
    
    for group in dupe_groups:
        if len(group) == 1: new_groups.remove(group)
    
    # new_groups holds now the remaining groups for logging purposes
    
    #if len(dupe_groups)>=1:
    #    print 'Found ',len(dupe_groups), ' groups of dupes, with a total of ', len(reduce(list.__add__, dupe_groups)), ' comics.'

    #
    #   End of Main Loop
    #
    ###########################################################

#### End report
    if options["summary"]:
        MessageBox.Show('Script execution completed correctly on: '+ str(len(books))+ ' books.\n - '+(missing_report and missing_report+' - ')+str(len(dupe_groups))+' duplicated groups processed.\n - '+str(len(new_groups))+' duplicated groups remain.\n - '+str(remain_comics)+' comics remain', 'Success', MessageBoxButtons.OK, MessageBoxIcon.Information)
    logfile.write('\n\n\n\ ########################################################### \n\n\n')
    logfile.write('Script execution completed correctly on: '+ str(len(books))+ ' books.\n'+str(len(dupe_groups))+' duplicated groups processed.\n'+str(len(new_groups))+' duplicated groups remain..\n'+str(remain_comics)+' comics remain')

#### Garbage collecting

    del dupe_groups
    del new_groups

    return


#### ============================================================================================================================
    
###############################
#
#    Read and parse rules files dmrules.dat
#    
    
def LoadRules(logfile, options):
    
    # Check if file exists
    if not File.Exists(RULESFILE):
        raise NoRulesFileException('Rules File (dmrules.dat) could not be found. Create it here:\n' + RULESFILE +
                                   '\n\nThe plugin folder has an example: ' + Path.Combine(SCRIPTDIRECTORY, 'dmrules.dat.demo'))
    logfile.write('Using rules file ' + RULESFILE + '\n\n')
    
    # Read file
    f = open(RULESFILE, 'r')
    all_lines = f.readlines()
    f.close()

    # Parse rules and filter out options
    options_list = []
    rules = []
    for line in Parse(all_lines):
        if line[2] == '@':
            options_list.append(line)
        elif line[2][0] == '@':
            options_list.append(line[:2] + ['@', line[2][1:]] + line[3:])
        else:
            rules.append(line)
    
    logfile.write('\n\n============= Beginning options reading ==================================\n\n')               
    logfile.write('Successfully read the following options: \n\n')
    for option in options_list:
        logfile.write('\tLine ' + str(option[0]) + ': ' + str(option[3:]) + '\n')
    logfile.write('\n')
            
    logfile.write('\n\n============= Beginning rules reading ==================================\n\n')               
    logfile.write('Successfully read the following rules: \n\n')
    for rule in rules:
        logfile.write('\tLine ' + str(rule[0]) + ': ' + str(rule[2:]) + '\n')
    logfile.write('\n')
      
    bool_options = ("movefiles", "removefromlib", "updateinfo", "verbose", "debug", "summary")
    int_options = ("sizemargin", "coverspages", "c2c_noads_gap")

    
#
#   Parse options
#
#               Checks if options need to have (and in fact do have) boolean or integer values

    bDict = {"false":False, "true":True}
     
    for option in options_list:
        opLineNum = option[0]
        opLine = option[1]
        
        if len(option) != 5:
            raise NoRulesFileException('Line ' + str(opLineNum) + ': Option "' + opLine + '" has wrong format')
            
        opName = option[3].lower()
        opVal = option[4].lower()

                                            # boolean option
        if opName in bool_options:
            opVal = opVal
            if opVal in bDict.keys():
                options[opName] = bDict[opVal]
            else:
                raise NoRulesFileException('Line ' + str(opLineNum) + ': Option "'+ opLine +'" value is invalid ("True" or "False" required)')
                
                                            # integer option
        elif opName in int_options:
            try:
                options[opName] = int(opVal)
            except:
                raise NoRulesFileException('Line ' + str(opLineNum) + ': Option "'+ opLine +'" value is invalid (integer required)')             
                                            # path option, already applied before the log was opened
        elif opName == "dupesdirectory":
            pass
                                            # failure
        else:
            raise NoRulesFileException('Line ' + str(opLineNum) + ': Option "'+ opLine +'" not recognized (' + str(opName) + ')')
   

    logfile.write('\n\n============= Beginning options parsing ==================================\n\n')               
    logfile.write('Using the following options: \n\n')
    for option in options:
        logfile.write('\t'+option.upper() + " = " + str(options[option]).upper()+'\n')
        
#
#   Parse rules
#

    logfile.write('\n\n============= Beginning rules parsing ==================================\n\n')               
    
    parsed_rules = []
        
    for rule in rules:
        parsed_rules.append(ParseRule(rule))            
			
    if VERBOSE:
        logfile.write('\nParsed rules:\n\n')
        for rule in parsed_rules:
            logfile.write('\t\t'+str(rule)+'\n')
    logfile.write('\n============= End of rules parsing ======================================\n\n\n\n')  

    return parsed_rules

    

def AsPercentage(args, index, defVal):
    if index < len(args):
        text = args[index]
    else:
        text = defVal
    
    if text[-1] == '%':
        num = text[:-1]
    else:
        num = text 
    
    try:
        return int(num)
    except:
        raise Exception('Invalid percentage value: ' + text)
    


known_rules = [
    [ ["pagecount", "keep", "fileless"],  lambda args: ["keep_pagecount_fileless"] ],
    [ ["pagecount", "remove", "fileless"],lambda args: ["remove_pagecount_fileless"] ],
    [ ["pagecount", "keep", "largest"],   lambda args: ["keep_pagecount_largest", AsPercentage(args, 0, "0%")] ],
    [ ["pagecount", "remove", "largest"], lambda args: ["remove_pagecount_largest", AsPercentage(args, 0, "0%")] ],
    [ ["pagecount", "keep", "smallest"],  lambda args: ["keep_pagecount_smallest", AsPercentage(args, 0, "0%")] ],
    [ ["pagecount", "remove", "smallest"],lambda args: ["remove_pagecount_smallest", AsPercentage(args, 0, "0%")] ],
    [ ["pagecount", "keep", "noads"],     lambda args: ["keep_pagecount_noads"] ],
    [ ["pagecount", "keep", "c2c"],       lambda args: ["keep_pagecount_c2c"] ],
    [ ["filesize", "keep", "largest"],    lambda args: ["keep_filesize_largest", AsPercentage(args, 0, "0%")] ],
    [ ["filesize", "remove", "largest"],  lambda args: ["remove_filesize_largest", AsPercentage(args, 0, "0%")] ],
    [ ["filesize", "keep", "smallest"],   lambda args: ["keep_filesize_smallest", AsPercentage(args, 0, "0%")] ],
    [ ["filesize", "remove", "smallest"], lambda args: ["remove_filesize_smallest", AsPercentage(args, 0, "0%")] ],
    [ ["pagesize", "keep", "largest"],    lambda args: ["keep_pagesize_largest", AsPercentage(args, 0, "0%")] ],
    [ ["pagesize", "remove", "largest"],  lambda args: ["remove_pagesize_largest", AsPercentage(args, 0, "0%")] ],
    [ ["pagesize", "keep", "smallest"],   lambda args: ["keep_pagesize_smallest", AsPercentage(args, 0, "0%")] ],
    [ ["pagesize", "remove", "smallest"], lambda args: ["remove_pagesize_smallest", AsPercentage(args, 0, "0%")] ],
    [ ["covers", "keep", "some"],         lambda args: ["keep_covers_all", False] ],
    [ ["covers", "keep", "all"],          lambda args: ["keep_covers_all", True] ],
    [ ["filename", "keep"],               lambda args: ["keep_with_words", args, [FILENAME]] ],
    [ ["filename", "remove"],             lambda args: ["remove_with_words", args, [FILENAME]] ],
    [ ["filepath", "keep"],               lambda args: ["keep_with_words", args, [FILEPATH]] ],
    [ ["filepath", "remove"],             lambda args: ["remove_with_words", args, [FILEPATH]] ],
    [ ["tags", "keep"],                   lambda args: ["keep_with_words", args, [TAGS]] ],
    [ ["tags", "remove"],                 lambda args: ["remove_with_words", args, [TAGS]] ],
    [ ["notes", "keep"],                  lambda args: ["keep_with_words", args, [NOTES]] ],
    [ ["notes", "remove"],                lambda args: ["remove_with_words", args, [NOTES]] ],
    [ ["text", "keep"],                   lambda args: ["keep_with_words", args, [FILENAME, FILEPATH, TAGS, NOTES, SCAN]] ],
    [ ["text", "remove"],                 lambda args: ["remove_with_words", args, [FILENAME, FILEPATH, TAGS, NOTES, SCAN]] ],
    [ ["scan", "keep"],                   lambda args: ["keep_with_words", args, [SCAN]] ],
    [ ["scan", "remove"],                 lambda args: ["remove_with_words", args, [SCAN]] ],
    [ ["filetype", "keep"],               lambda args: ["keep_with_words", args, [FILETYPE]] ],
    [ ["filetype", "remove"],             lambda args: ["remove_with_words", args, [FILETYPE]] ],
    [ ["keep", "first"],                  lambda args: ["keep_first"] ],
]


def ParseRule(rule):
    line_num = rule[0]
    line = rule[1]
    rule_tokens = rule[2:]
    
    # Try to match to a known command
    for cmd in known_rules:
        tokens = cmd[0]
        action = cmd[1]
        
        if len(rule_tokens) < len(tokens):
            continue
        
        # Check it the rule matches the command
        matches = True
        for i in range(len(tokens)):
            if tokens[i] != rule_tokens[i]:
                matches = False
                break;
        
        if not matches:
            continue
        
        args = rule_tokens[len(tokens):]
        
        try:
            result = [line]
            result.extend(action(args))
            return result
        except Exception, ex:
            raise NoRulesFileException('Line ' + str(line_num) + ': ' + str(ex) + '\n' + line)
    
    # If got here not command was matched
    raise NoRulesFileException('Line ' + str(line_num) + ': Rule could not be parsed:\n' + line) 



class NoRulesFileException(Exception):
    pass
    
