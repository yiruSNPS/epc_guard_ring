#!/usr/bin/tclsh

set status "PASS"
set statusLog "\[Result\] = PASS, \[GDS\] = PASS, \[LVL\] = CLEAN "

# Check if lvl.rep exists
if {![file exists lvl.rep]} {
    set status "FAIL"
    set statusLog "\[Result\] = FAIL, \[GDS\] = FAIL, \[LVL\] = NO_FILE "
} else {
    set qaResultFile [open lvl.rep ]
    set lines [split [read $qaResultFile] "\n"]
    close $qaResultFile

    foreach line $lines {
        #puts "$line"
        if {[regexp {ERR} $line]} {
            #puts  "there is LVL mismatch"
            set status "FAIL"
            set statusLog "\[Result\] = FAIL, \[GDS\] = PASS, \[LVL\] = CLEAN "
        }
    }
}

file delete [glob -nocomplain 03_QAResult*]

set resultFolder "03_QAResult_$status"
exec mkdir $resultFolder
if {[file exists chkResult]} {
    exec cp -r chkResult $resultFolder/GR_LVL
}
if {[file exists lvl.rep]} {
    exec cp lvl.rep $resultFolder/GR_LVL.txt
}

set qaErrLog [open $resultFolder/03_QAResult_$status w]
puts $qaErrLog "$statusLog"
close $qaErrLog
