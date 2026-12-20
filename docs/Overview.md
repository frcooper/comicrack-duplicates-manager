## Introduction ##

Removing duplicate ecomics can be a very time consuming process when done by "hand", both, in Windows Explorer or within Comicrack. This script aims to help automate that process **following a simple "rules-based" approach**.

Consider the following complex situation posted by one of the fellow members of the Comicrack forum:

> _e.g. Suppose we have 3 different scans of a book.. like Comic 1 (Scanner X), Comic 1 (Scanner Y), and Comic 1 (Scanner Z). Now, I always prefer Scanner X more than Y more than Z. So, I would like to keep the Scanner X book here. A simple scenario._

> Next step is bit complicated. Here we have Comic 1 (Scanner X), and Comic 1 (two covers) (Scanner Y). Obviously, I prefer comics with maximum number of covers. But, Scanner X is the preferred one. So, what do we do here?

> The last and the most difficult one. Here we again have 3 scans.. Comic 1 (c2c) (Scanner X), Comic 1 (two covers) (noads) (Scanner Y), and Comic 1 (two covers) (c2c) (Scanner Z). The preference is c2c. Now, add this to the previous 2 preferences (X>Y>Z and number of covers) ,and we have a headache at our hands.


Dealing with this is not easy... but I think the rules approach is the way to go.


The script works as follows:

  * user defines the rules to process duplicate files (see below)

  * script tries to identify duplicated files, grouping them

  * for each group, the script applies the user defined rules until it reaches the end of the rules list, or only one comic remains in the group

  * if any rule would cause the group to get empty (delete all comics) the rule will be skipped

  * a book whose file is missing (deleted or moved outside ComicRack, or on a drive that isn't connected) is left out before the rules run, so it can't be kept in place of a copy that exists. With `REMOVEFROMLIB` on, it is also removed from the library, but only when another copy of the issue exists and its drive is connected. The log lists it as `MISSING`

  * files are moved to a dump directory and/or removed from library (see [UserConfiguration](UserConfiguration.md)). If the dump directory already has a file with that name, the moved file gets a number: `Name (2).cbz`. A book whose file can't be moved stays in the library

So far the script is at a very early stage with no fancy interface, so it requires some file editing to configure and set the rules... improvements will come, I hope.

F.Y.I, the following rules would accomplish what our fellow forum user requires:

```
    text   keep   c2c
    covers keep   all
    text   keep   ScannerX
    text   keep   ScannerY
    text   keep   ScannerZ
 
```


---


## Installation ##

Download from [the downloads section](https://github.com/frcooper/comicrack-duplicates-manager/releases). The script is packed as a `.crplugin` file, so you can install it from Comicrack or double-click in explorer. In either case, the installation will create a new directory in the scripts directory.


---


## Editing Rules File ##

Now you need to create the file `dmrules.dat` in `%APPDATA%\cYo\ComicRack Community Edition\PluginData\Duplicates Manager\dmrules.dat` (a portable ComicRack uses its own `Data` folder instead of `%APPDATA%\cYo\ComicRack Community Edition`), to include the rules you want to use (start from `dmrules.dat.demo` in the plugin folder). It lives outside the plugin folder because ComicRack deletes that folder when the plugin is uninstalled. See [RulesFileSyntax](RulesFileSyntax.md) for details. I am sorry you need to do this manually... sometime there will be a fancy windows form for this...


---


## User configuration ##

There are a series of parameters you can configure. See [UserConfiguration](UserConfiguration.md) for that. In any case, be aware that:


**NOTE FOR VERSION 0.5** : Since I do not want to mess with your files & library before we are sure this thing works right,
|**the script out of the box will not move or remove any comic, just log what it would do in the logfile. To enable the actual processing of files you need to edit the file `constants.py` and set to true the variables `MOVEFILES` and `REMOVEFROMLIB` or set the values in the `dmrules.dat` (preferred).** See the [Configuration Options](UserConfiguration.md) Wiki page for details.|
|:------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|


---


## Usage ##

Select your comics in Comicrack, launch the script, and pray! The `logfile.log` file in the dump directory will tell you what happened! Logs from earlier runs are kept in its `logs` folder.

See [TipsAndTricks](TipsAndTricks.md) for further help! And you can check also the threat in ComicRack for further discussion Discussion is provided in the ([comicrack support forum, archived](https://web.archive.org/web/20161013114923/http://comicrack.cyolito.com/forum/13-scripts/12076-duplicates-manager)).

## Smart-list rules ##

The plugin also adds three rules for smart lists, under **User Scripts**. They group books the same way the manager does, but only list them, so you can look before anything is moved or deleted:

- **Duplicates: same issue** lists every book that has another copy of the same issue: the same ComicVine id, or the same series, volume and number.
- **Duplicates: extra copies only** lists the same books minus the copy to keep in each group. It keeps the scraped copy first, then the higher page resolution (when ComicRack knows it for every copy), then more pages, then the bigger file. This is a rough guide, not a quality check.
- **Scan and digital: same issue** lists the issues you hold both as a scan of a print copy and as a digital release, with every copy of each.

Cover variants (#1A, #1B, ...) are kept apart from the plain issue even when they share its ComicVine id, and a black and white edition only matches other black and white copies.

A one-page book tagged `Art` is cover art (a variant cover filed under the issue's series and number, for example), not a copy of the issue, so it is never grouped with anything. A longer book tagged `Art` is still matched as usual.

A scan of a print copy and the digital release of the same issue are not duplicates. The custom value `Medium` (`Physical` or `Digital`, set by a Data Manager rule) keeps them apart, in the manager and in the first two rules. A book with no `Medium` can match either kind, but never links a scan to a digital copy.

For the other views, use ComicRack's own **Custom Value** rule with the name `Medium`: *is* `Physical` for scans only, *is* `Digital` for digital releases only, and *is* left empty for books whose medium is unknown.

A rule only sees the books that the rules above it let through. Put every exclusion (paths, tags, ...) above the duplicates rule, never below it: a rule below would remove one copy of a pair and leave the other on its own.

These rules replace the separate DuplicateIssues script, which used the same rule names. Remove that script if you have it installed.
