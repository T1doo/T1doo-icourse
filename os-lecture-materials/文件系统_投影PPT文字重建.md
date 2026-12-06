# 文件系统：投影 PPT 文字重建（2026-12-03 第 12 节 1:02 起）

这一章还没有课件 PDF。下面是老师投影的每一页（自动 OCR，空格常被吞掉、个别字母会认错），按时间顺序；同一页被截了多次时只保留第一次。图在 2026-12-03/kept/ 里，以截图为准。课件到了以后这份就可以不用了。

## 1h02m16s — What isafile?

截图：kept/1h02m16s_screen.jpg

    Whatisafile?
    A file is a named collection of related information
    that is recorded on secondarystorage
    Data cannot be written to secondary storage
    unlesstheyarewithina file.

## 1h03m38s — FileNaming (1)

截图：kept/1h03m38s_screen.jpg

    文件命名
    Filesareanabstractmechanism,providing away
    to store/read information on/from the disk
    When a process creates a file, it gives the filea name
    When the processterminates,thefile continues to
    itsname（按名访问）

## 1h04m34s — FileNaming(2)

截图：kept/1h04m34s_screen.jpg

    Theexactruleforfilenamingvaryfromsystemto
    system
    All current operating systems allow strings of one to eight
    lettersaslegalfilenames
    Somefilesystems(UNIX)distinguishbetweenupperand
    lowercaseletters,whereasothers(MS-DOS)donot
    Manyoperatingsystemssupporttwo-partfilenames,
    separated by a period.The part following the period is called
    thefileextension
    In somesystem(UNIX),file extensions are just conventions and
    conveyno actual information to the computer
    Windows is awareof the extensions and assigns meaning to
    them

## 1h06m13s — TwoTypes of Files

截图：kept/1h06m13s_screen.jpg

    Twotypesof files:
    Low-Level,Byte-StreamFiles
    （低级字节流文件）
    StructuredFiles
    （结构化文件）

## 1h06m27s — Low-Level Byte-Stream Files

截图：kept/1h06m27s_screen.jpg

    Byte-streamfile（字节流文件）isanamedsequence
    of bytes indexed by the nonnegative integers
    It canbethought of as a largearray of bytes (ora byte
    stream),eachbytewithanindex..
    By convention, every process thatopens afileusesa
    file position to reference a particularbyte in the file
    When the file is opened, the file position references the first
    byteinthefile
    Each k-byteread or writeoperationadvances the file
    positionbyavalueofk
    At any given moment afterthe file has been opened,the file
    position references the next byte in the fileto be read
    fromorwrittento.

## 1h08m59s — Stream-Block Translation

截图：kept/1h08m59s_screen.jpg

    fid=open("filename",-);
    read(fid,buf,buflen);
    babb2
    close(fid):
    int open(...)(...)
    int close(...)(...)
    int read(...)(...)
    Stream-BlockTranslation
    int write(...)(...)
    int seek(...)(...)
    Storage device response to commands

## 1h11m59s — Stream-BlockTranslation

截图：kept/1h11m59s_screen.jpg

    fid=open("filename",-);
    read(fid,buf,buflen);
    bab.ba
    close(fid);
    int open(...)(...)
    int close(...)(...)
    int read(...)(...)
    Stream-BlockTranslation
    int write(...)(...)
    int seek(...)(...)
    Storage device response to commands

## 1h12m03s — Low-LevelByte-StreamFiles

截图：kept/1h12m03s_screen.jpg

    TypicalOperations
    Typical operationsonabyte-streamfile
    open(filename):Thisoperation prepares thefileforreading
    or writing.
    close(fileID):deallocates theinternal descriptorscreated
    when the file is opened,along withany other resources used by
    the file system to manage the byte-stream l/O.
    read(fileID,buffer,length):copiesablockof
    length(orfewer)bytesbeginningatthe currentfileposition
    into thebufferforthe specifiedfileidentifier,fileID.
    write(fileID,buffer,length):writesthelength
    bytes of the informationfrom thebufferto the current file
    position and then increments the fileposition by length
    seek(fileID,fileposition):changesthevalueofthe
    fileposition to thevalue of theparameter.

## 1h25m44s — Direct(orRelative)Access

截图：kept/1h25m44s_screen.jpg

    A direct-access fileallows arbitrary blocks to
    be read orwritten.
    The file is viewed as numbered sequence ofblocks
    orrecords.
    There is no restrictions on the order of reading or
    writing fora direct-access file
    The direct access methodis based on adisk
    modelofafile
    Databases are often of this type.

## 1h26m38s — Direct(orRelative)Access

截图：kept/1h26m38s_screen.jpg

    Forthedirect-access methodthe file
    operations must be modified to include
    the blocknumber as a parameter
    Thus, we have to read n,where n is the
    relative block number,ratherthan read next
    and write n rather than write next.
    Alternatively,to retain read nextand write
    next,we can add an operation position file
    ton.
    Arelative block numberisanindex
    relative to the beginning of the file.

## 1h27m28s — Simulation of Sequential Access on a

截图：kept/1h27m28s_screen.jpg

    Direct-Access File
    It is easy to simulate sequential access on
    direct-accessfiles
    SequentialAccess
    Implementation fordirect access
    reset
    cp=0;
    read next
    read cpi
    cp=cp+1;
    write next
    write cpi
    cp = cp +1;

## 1h30m07s — Example of Index and Relative Files

截图：kept/1h30m07s_screen.jpg

    Adams
    Arthur
    Smitb, John
    Soclal-Security
    age
    Asher
    Smith

## 1h32m45s — File Directories

截图：kept/1h32m45s_screen.jpg

    文件目录

## 1h39m12s — Logical Structure of a Directory

截图：kept/1h39m12s_screen.jpg

    Themostcommonschemesforthelogical
    structure of a directory:
    Single-Level Directory
    Two-LevelDirectory
    Tree-Structured Directories
    Acyclic-GraphDirectories

## 1h39m38s — Single-Level Directory-I

截图：kept/1h39m38s_screen.jpg

    The simplest directory structure is a list of
    entries,oneforeachfile
    This structure could be represented by a simple
    sequential file,with the file name serving as the
    key
    Disadvantages:
    Grouping problem:Provides no help in organizing
    the files (the usermay wish to organize the files
    intoprojects)
    Naming problem:Forces userto be careful not to
    usethe same namefortwo different files
    Even worse ona multi-user shared system

## 1h40m18s — Single-LevelDirectory-I

截图：kept/1h40m18s_screen.jpg

    The simplest directory structure is a listof
    entries,oneforeachfile
    This structure could be represented by a simple
    sequential file,withthe file name serving as the
    key
    Disadvantages:
    Grouping problem:Provides no help in organizing
    the files (the usermay wish to organize the files
    intoprojects)
    Naming problem:Forces userto be careful not to
    use the same name fortwo differentfiles
    Evenworse ona multi-usershared system

## 1h43m07s — Single-Level Directory-l

截图：kept/1h43m07s_screen.jpg

    Thesimplest directory structureis a listof
    entries,oneforeachfile
    This structure could be represented by a simple
    sequential file, with the file name serving as the
    key
    Disadvantages:
    Grouping problem:Provides no help in organizing
    the files (the user may wish to organize the files
    intoprojects)
    Naming problem:Forces userto be careful not to
    usethe same name fortwo differentfiles
    Even worse on a multi-usershared system

## 1h43m37s — Single-Level Directory-I

截图：kept/1h43m37s_screen.jpg

    The simplestdirectorystructureis a listof
    entries,oneforeachfile
    This structure could be represented by a simple
    sequential file, with the file name serving as the
    key
    Disadvantages:
    Grouping problem:Provides no help in organizing
    the files (the user may wish to organize the files
    intoprojects)
    Naming problem:Forces userto be careful not to
    usethe samenamefortwo different files
    Evenworse ona multi-usershared system

## 1h56m35s — Single-Level Directory-ll

截图：kept/1h56m35s_screen.jpg

    Rootdirectory
    A single-level directory system containing five files

## 1h57m25s — Two-level Directory-I

截图：kept/1h57m25s_screen.jpg

    lnthetwo level scheme,thereisone separate
    directory for each user, and a master
    directory
    Masterdirectory contains entryforeach user,
    provides address and access control information
    Each user directory is a simple list of files forthat
    user
    Advantage
    This structure effectively isolates one userfrom
    another, and thus solves thename-collision
    problem

## 1h58m07s — Two-levelDirectory-I

截图：kept/1h58m07s_screen.jpg

    In thetwo level scheme,there is one separate
    directoryfor each user, andamaster
    directory
    Master directory contains entryfor each user,
    provides address and access control information
    Eachuser directory is a simple list of files forthat
    user
    Advantage
    This structureeffectivelyisolates one userfrom
    another, and thus solves the name-collision
    problem

## 1h58m13s — Two-levelDirectory-l

截图：kept/1h58m13s_screen.jpg

    In the two level scheme,thereis one separate
    directory for each user, and a master
    directory
    Master directorycontains entryfor eachuser,
    provides address and access control information
    Each userdirectory is a simple list of files forthat
    user
    Advantage
    This structure effectivelyisolates one userfrom
    another,and thus solves the name-collision
    problem

## 1h58m19s — Two-levelDirectory-I

截图：kept/1h58m19s_screen.jpg

    In thetwo level scheme,thereisoneseparate
    directory foreach user, and a master
    directory
    Masterdirectory contains entryforeach user,
    provides address and access control information
    Each userdirectory is a simple list of files for that
    user
    Advantage
    This structure effectivelyisolates one user from
    another,and thussolves the name-collision
    problem

## 1h58m33s — Two-level Directory-ll

截图：kept/1h58m33s_screen.jpg

    Disadvantages
    File names must be unigue within the
    collection of files ofa single user
    Asingleusermayowna large numberof files
    Still providesno helpin structuring
    collectionsoffiles

## 1h58m53s — Two-level Directory - Ill

截图：kept/1h58m53s_screen.jpg

    Rootdirectory
    user3
    user2
    userl
    blasn

## 2h00m12s — ---Root directory

截图：kept/2h00m12s_screen.jpg

    User
    directory
    User
    subdirectory

## 2h04m06s — AbsolutePathName

截图：kept/2h04m06s_screen.jpg

    Absolutepathnamesalwaysstartattheroot
    directory and are unique.
    Anexample:/usrlastmailboxmeansthattherootdirectory
    contains a subdirectory usr,which in turn contains a subdirectory
    astwhichcontainsthefilemailbox
    Different OSes mayusedifferentseparators forthe
    components of thepath
    UNIX:/usr/ast/mailbox
    Windows:lusrlast/mailbox
    MULTICS:>usr>ast>mailbox
    If the first character of the path name is the
    separator, then the path is absolute.

## 2h06m27s — RelativePathName

截图：kept/2h06m27s_screen.jpg

    The relativepath nameisusedin conjuctionwiththe
    conceptofworkingdirectory
    For example:if the current working directory is /usrlast, then
    thefilewith absolutepathname/usrlast/mailboxcanbe
    referencedsimplyasmailbox
    Most OSes that support a hierarchical directory
    system have two special entries in every directory,
    and""
    Dot refers to the current directory,dotdot refers to its parent
    (exceptintherootdirectory,whereitreferstoitself)

## 2h09m19s — Acyclic-GraphDirectories(1)

截图：kept/2h09m19s_screen.jpg

    FileSharing
    When several users are working togetheron
    a project,it is often convenient for a shared
    file/directoryto appearsimultaneously in
    different directories belonging to different
    users
    Anacyclic-graph allows directoriesto have
    shared subdirectories and files.
    The same file or subdirectory may be in two (or
    more)different directories.
    Two techniques:hard linking and symbolic linking
    (orsoftlinking)

## 2h11m03s — ---Rootdirectory

截图：kept/2h11m03s_screen.jpg

    Oneof C'sfilesisnowpresent
    one of B's directories as well.
    The connectionbetweenB's
    directory and the shared file is
    Shared
    calledalink（链接）
    file

## 2h12m16s — Acyclic-Graph Directories-Il

截图：kept/2h12m16s_screen.jpg

    Hard Linking
    To make user B share one of the user C's
    files,can we copy the related directory entry
    of the file into the directory of B?
    Problem 1:what if thedirectory entry contains the
    addresses of the data blocks of thefile
    Problem 2:what if the user C will deletethe file
    somelater?
    One solution(adoptedbyUNiX):
    Disk blocksare not listed indirectories,but ina
    little data structureassociatedwiththefileitself
    This little data structure is the i-node
    The directories would then point justto the littledata
    structure.
    Thei-node contain a link-countfield

## 2h18m55s — HardLinking

截图：kept/2h18m55s_screen.jpg

    Should Directories contain Disk Addresses of Files
    Forhard linking,the disk addresses offiles
    should not be present in directory entries
    Otherwise,a copyof thediskaddresseswill have
    to be made in B's directory when the file is linked
    if eitherBor C subsequentlyappends to the file,thenew
    blockswill be listed only inthedirectoryof theuser doing
    the append.This change will be invisible to theotheruser
    lnstead,diskblocksare listedina littledata
    structure associated with the file itself.
    The directories would then point just to the little
    data structure(UNIXadoptsthisapproach)

## 2h25m14s — Acyclic-Graph Directories-Il

截图：kept/2h25m14s_screen.jpg

    Symbolic Linking
    UserB linkstooneofuserCsfilesby
    having the system create a new fileof type
    LINK, and entering that file in B' s directory
    The new file contains just the pathname of the
    fileto which itis linked.
    When user B reads from the linked file,the OS sees
    that the file being read from is of type LiNK, looks
    up the name of the file, and reads that file.
    This approach iscalled symbolic linking,to
    contrast it with traditional (hard) linking

## 2h26m14s — Acyclic-GraphDirectories-ll

截图：kept/2h26m14s_screen.jpg

    Symbolic Linking
    Withsymboliclinks,onlythetrueownerhas
    a pointer to the i-node. Users who have
    linked tothefile justhavepathnames,not
    inodepointers
    When theownerremovesthefile,it is destroyed.
    Subsequent attempts to use the file via a symbolic
    link will fail when the system is unable to locate the
    file.
    Removing a symbolic link does not affect the file at
    all.

## 2h34m13s — Hard Links

截图：kept/2h34m13s_screen.jpg

    prompt> echo hello > file
    prompt> cat file
    hello
    #Hard link new file file2to an
    prompt> ln file file2
    existing file
    prompt> cat file2
    hello
    #Examine the inode numberof
    prompt> ls -i file file2
    67158084fi1e
    files
    67158084fi1e2
    prompt>

## 2h38m06s — SymbolicLinks

截图：kept/2h38m06s_screen.jpg

    prompt>echo hello > file
    Create a symbolic link using
    prompt> ln -s file file2
    the same program In with
    prompt> cat file2
    -s flag
    hello
    A symbolic link is actually a
    ... regular file
    file itself, of a different type.
    prompt> stat file2
    symbolic link

## 2h39m14s — SymbolicLinks

截图：kept/2h39m14s_screen.jpg

    prompt> ls -al
    29May
    2remzi remzl
    drwxr-x---
    319:10/
    drwxt-x---27 remzi remzi4096May
    315:14./
    May
    1 remzi remzi
    3 19:10 file
    May
    l remzi remzi
    lrwXrwXrwX
    3 19:10 file2 ->file
    A symbolic link is formed by holding the pathname
    (file)of thelinked-to fileas thedata of thelinkfile.
    prompt>echo hello >alongertilename
    prompt>ln -s alongerfilename file3
    prompt> ls -al alongerfilename file3
    6May 319:17 alongerfilename
    15
    If welink to alongerpathname (alongerfilename),
    the link file would be bigger.

## 2h40m34s — SymbolicLinks

截图：kept/2h40m34s_screen.jpg

    prompt> echo hello >file
    prompt> ln -s file file2
    prompt> cat file2
    hello
    prompt> rm file
    prompt> cat file2
    cat: file2:No such file or directory
    Removing the original file named file will cause the
    link to pointto a pathname that no longerexists

