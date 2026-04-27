#!/bin/bash

#if [ -e appendOALibs.txt ]; then
#    rm -rf appendOALibs.txt
#fi
#echo -e " DEFINE $pgrPatternLib ./$pgrPatternLib" >> ./appendOALibs.txt

./appendOALibs.tcl
#./mkComb.pl  PGR.conf PGR.patt
#./mkPatt.pl  PGR.patt tsmcA14 $pgrPatternLib size good 10
####./mkPatt.pl  PGR.patt tsmcA14 $pgrPatternLib width good 10

#for pattern in `ls ./qsub_$pgrPatternLib`
#    do
#        echo $pattern
#        ./qsub_$pgrPatternLib/$pattern
#
#    done

#echo `grep INCLUDE lib.defs | grep -v "\#"| sed 's/INCLUDE //g' | sed 's/lib.defs//g'`
pdkPath=`grep INCLUDE lib.defs | grep -v "\#"| sed 's/INCLUDE //g' | sed 's/lib.defs//g'`
echo $pdkPath
libPath=${pdkPath}"tsmcA14"
layerMap=${pdkPath}"tsmcA14/tsmcA14.layermap"

#echo $layerMap
if [ -d "tsmcA14" ]; then
    rm -rf ./tsmcA14
fi
mkdir ./tsmcA14
cp $layerMap ./tsmcA14

if [ -d gds_PGR_OA ]; then
    rm -rf gds_PGR_OA
fi

./mkGdsOnly.pl 5 PGR_OA

mkdir -p ./gds_PGR_OA/All
cd ./gds_PGR_OA
mv *.gds ./All
rm -rf *.pcell
rm -rf *.pcellInst
cd $workPath
#
./chkMoreLVL.pl
./chkLVLResult.pl

if [ -d 03_QAResult_* ]; then
    rm -rf 03_QAResult_*
fi
./qaResult.tcl
