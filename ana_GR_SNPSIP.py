import copy, time, re
import traceback
import thread

import ilList
import os
import math

from cni.dlo import *

from cni.integ.common import (
    Dictionary,
    stretchHandle,
    stretchHandleCustom,
    isOdd,
    isEven
)

from PcellSupport import (
    SScalCutNum,
    SSrangeCheck,
    convertScaledNumberString,
    ListConversion
)

from decimal import Decimal
from datetime import datetime
import profile

#use the following line for PyCell Studio 4.2.8
#from ilList import CDF
#use the following line for PyCell Studio 4.3.3 and later version
from cni.integ.cdfUtil import CDF

paramList = [ "pointList", "polyWidth", "polyPitch", "grWidthFinger", "grWidthFingerLeft", "grWidthFingerRight", "FB_layer", "vtLayer", "vtStyle", "nwStyle", "createCMD", "createM0", "M0_Track_H220", "ODT"]
#subParams = [""]

class main( DloGen):
    @classmethod
    def defineParamSpecs(cls, specs):
        (libName, cellName, viewName) = DloGen.currentDloGen().getName().split("/")
        cdf = CDF.forCell(libName, cellName)
        libName = DloGen.currentDloGen().getLib()

        for ele in paramList:
            specs(ele,eval("cdf.parameters."+ele+".defValue"))

    def setupParams(self, params):
        for key in params:
            setattr(self, key, params[key])

    def genLayout(self):
        for param in paramList:
            string = param + " = self." + param
            exec(string)

        pointList = ListConversion.ilToPythonList(self.pointList)
        #pointList = self.pointList
        #print("debug: pointList = ", pointList)
        if pointList == "nil": return
        if len(pointList[1:]) < 2: return

        closedFlag = self.checkPointListClosed(pointList)

        (x,y) = pointList[0]
        (X,Y) = pointList[0]
        for point in pointList:
            if point[0] < x:
                x = point[0]
            if point[0] > x:
                X = point[0]
            if point[1] < y:
                y = point[1]
            if point[1] > Y:
                Y = point[1]

        grX0 = X-x
        grY0 = Y-y
        # Store origin offset for later use
        originX = x
        originY = y
        #print ("debug: grX0, grY0", grX0, grY0)
        #print ("debug: M0_Track_H220", self.M0_Track_H220)
        # ---poly width ---#
        polyLen = 0.003
        polyPitch = 0.044

        if self.polyWidth == '0.009':
            polyLen   = 0.009
            polyPitch = 0.055
            self.M0_Track_H220 = '9T'

        ulcGrp = Grouping()
        llcGrp = Grouping()
        urcGrp = Grouping()
        lrcGrp = Grouping()
        lGrp   = Grouping()
        rGrp   = Grouping()
        tGrp   = Grouping()
        bGrp   = Grouping()

        leGrp  = Grouping()
        lfGrp  = Grouping()
        liGrp  = Grouping()

        if self.FB_layer != "FB_9":
            useCell = self.genUseCellName("C","f", self.polyWidth, self.M0_Track_H220)

            # ---value setting ---#
            minFinger = 3
            halfPolyPitch = polyPitch/2.0
            m0Track = self.M0_Track_H220

            # ---calculate unit size---#
            uniInst = Instance(useCell)
            xSize = uniInst.getBBox(ShapeFilter(Layer("FB_AN"))).getRight()
            ySize = uniInst.getBBox(ShapeFilter(Layer("FB_AN"))).getTop()
            #print("debug: xSize, ySize", xSize, ySize)
            odBBox = uniInst.getBBox(ShapeFilter(Layer("OD")))
            odCenter = (odBBox.getTop()+odBBox.getBottom())/2.0
            uniInst.destroy()

            rowNum = int((grY0-2*odCenter)/ySize)
            if rowNum <1 :
                rowNum = 1
            grY = rowNum*ySize + 2*odCenter
            #print("debug : rowNum", rowNum)

            #leftFinger  = self.grWidthFinger
            leftFinger  = self.grWidthFingerLeft
            rightFinger = self.grWidthFingerRight

            #---upperLeft corner--- #
            instUpLeft_e = InstanceArray(self.genUseCellName("C","e",self.polyWidth, self.M0_Track_H220), 0, 0, 1, 1)
            #print ("useCellName",self.genUseCellName("C","e",self.polyWidth, self.M0_Track_H220))
            poX = instUpLeft_e.getBBox(ShapeFilter(Layer("PO"))).getLeft()
            instUpLeft_e_refX = -1*poX - polyLen/2.0 - (leftFinger-minFinger)*polyPitch
            instUpLeft_e.moveBy(instUpLeft_e_refX, grY-odCenter)
            ulcGrp.add(instUpLeft_e)

            instUpLeft_f_refX = instUpLeft_e.getBBox(ShapeFilter(Layer("FB_AN"))).getRight()
            instUpLeft_f = InstanceArray(self.genUseCellName("C","f",self.polyWidth, self.M0_Track_H220), xSize, ySize, 1, leftFinger-2)
            instUpLeft_f.moveBy(instUpLeft_f_refX,grY-odCenter)
            ulcGrp.add(instUpLeft_f)

            instUpLeft_i_refX = instUpLeft_f.getBBox(ShapeFilter(Layer("FB_AN"))).getRight()
            instUpLeft_i = InstanceArray(self.genUseCellName("C","i",self.polyWidth, self.M0_Track_H220), 0, 0, 1, 1)
            instUpLeft_i.moveBy(instUpLeft_i_refX,grY-odCenter)
            ulcGrp.add(instUpLeft_i)

            # --lowerLeft corner-- #
            llcGrp = ulcGrp.clone().mirrorX(grY/2.0)

            # --left vertical-- #
            instLeft_refY = llcGrp.getBBox(ShapeFilter(Layer("FB_AN"))).getTop()
            instLeft_e = InstanceArray(self.genUseCellName("V","e",self.polyWidth, self.M0_Track_H220), xSize, ySize, rowNum, 1).moveBy(instUpLeft_e_refX, instLeft_refY)
            instLeft_f = InstanceArray(self.genUseCellName("V","f",self.polyWidth, self.M0_Track_H220), xSize, ySize, rowNum, leftFinger-2).moveBy(instUpLeft_f_refX, instLeft_refY)
            instLeft_i = InstanceArray(self.genUseCellName("V","i",self.polyWidth, self.M0_Track_H220), xSize, ySize, rowNum, 1).moveBy(instUpLeft_i_refX, instLeft_refY)
            lGrp.add(instLeft_e)
            lGrp.add(instLeft_f)
            lGrp.add(instLeft_i)

            # --top horizontal-- #
            crnFbanX = instLeft_i.getBBox(ShapeFilter(Layer("FB_AN"))).getRight()
            colNum = int((grX0 - crnFbanX*2)/xSize)

            if colNum < 5:
                colNum = 5
            #Note : for positive "inerFgr"

            grX = colNum*xSize + 2*crnFbanX
            inerFgr = int(colNum-2*2)
            #print("debug: inerFgr = ", inerFgr)

            instTop_d1 = InstanceArray(self.genUseCellName("H","d",self.polyWidth, self.M0_Track_H220), xSize, ySize, 1, 1).moveBy(crnFbanX, grY-odCenter)
            instTop_i1 = InstanceArray(self.genUseCellName("H","i",self.polyWidth, self.M0_Track_H220), xSize, ySize, 1, 1).moveBy(crnFbanX+xSize, grY-odCenter)
            tGrp.add(instTop_d1)
            tGrp.add(instTop_i1)
            instTop_f = InstanceArray(self.genUseCellName("H","f",self.polyWidth, self.M0_Track_H220), xSize, ySize, 1, inerFgr).moveBy(crnFbanX+xSize*2, grY-odCenter)
            instTop_d2i2 = tGrp.clone().mirrorY(grX/2.0)
            tGrp.add(instTop_f)
            tGrp.add(instTop_d2i2)

            # --upperRight corner-- #
            #urcGrp=ulcGrp.clone().mirrorY(grX/2.0)
            instUpRight_i = instUpLeft_i.clone().mirrorY(grX/2.0)
            urcGrp.add(instUpRight_i)

            instUpRight_f_refX = instUpRight_i.getBBox(ShapeFilter(Layer("FB_AN"))).getRight()
            instUpRight_f = InstanceArray(self.genUseCellName("C","f",self.polyWidth, self.M0_Track_H220), xSize, ySize, 1, rightFinger-2).moveBy(instUpRight_f_refX, grY-odCenter)
            urcGrp.add(instUpRight_f)

            instUpRight_e_refX = instUpRight_f.getBBox(ShapeFilter(Layer("FB_AN"))).getRight()
            instUpRight_e = instUpLeft_e.clone().mirrorY(grX/2.0).moveBy((rightFinger-leftFinger)*xSize,0)
            urcGrp.add(instUpRight_e)

            # --right vertical-- #
            #rGrp=lGrp.clone().mirrorY(grX/2.0)
            instRight_i = instLeft_i.clone().mirrorY(grX/2.0)
            rGrp.add(instRight_i)
            instRight_f = InstanceArray(self.genUseCellName("V","f",self.polyWidth, self.M0_Track_H220), xSize, ySize, rowNum, rightFinger-2).moveBy(instUpRight_f_refX, instLeft_refY)
            rGrp.add(instRight_f)
            instRight_e = instLeft_e.clone().mirrorY(grX/2.0).moveBy((rightFinger-leftFinger)*xSize,0)
            rGrp.add(instRight_e)

            # --lowerRight corner-- #
            lrcGrp = urcGrp.clone().mirrorX(grY/2.0)

            # -- bottom horizontal-- #
            bGrp = tGrp.clone().mirrorX(grY/2.0)

            # -- Apply origin offset to all groups --#
            for grp in [ulcGrp, urcGrp, llcGrp, lrcGrp, lGrp, rGrp, tGrp, bGrp]:
                grp.moveBy(originX, originY)

            llcGrp = llcGrp.getLeafComps()
            lrcGrp = lrcGrp.getLeafComps()
            urcGrp = urcGrp.getLeafComps()
            ulcGrp = ulcGrp.getLeafComps()
            lGrp   = lGrp.getLeafComps()
            rGrp   = rGrp.getLeafComps()
            tGrp   = tGrp.getLeafComps()
            bGrp   = bGrp.getLeafComps()

            for eachGrp in [ulcGrp, urcGrp, llcGrp, lrcGrp, lGrp, rGrp, tGrp, bGrp]:
                for insts in eachGrp:
                    comps = insts.flatten().getLeafComps()
                    for j in comps:
                        layerName = j.getLayer()
                        if self.FB_layer=="FB_1" and layerName in self.removeLayersDef():
                            j.destroy()

                        # --M0 coloring-- #
                        if m0Track == '6T' and eachGrp in [llcGrp, lrcGrp, bGrp] and layerName==Layer('M0'):
                            if j.getColorMask()==('ANCHORED','MASKCOLOR1'):
                                j.setColorMask('ANCHORED','MASKCOLOR2')
                            else:
                                j.setColorMask('ANCHORED','MASKCOLOR1')

                        # --PSub GR-- #
                        if self.ringImpLayer == "PP" and layerName == Layer('NP'):
                            Rect(Layer("PP"), j.getBBox())
                            Rect(Layer("PCONV"), j.getBBox())
                            Rect(Layer("PTAP"), j.getBBox())
                            Rect(Layer("HSOD"), j.getBBox())
                            j.destroy()

                        if self.nwStyle == "None" and layerName == Layer('NW'):
                            j.destroy()

                        # --vt layer option-- #
                        if layerName == Layer('VTS_P'):
                            if self.vtLayer !='OFF':
                                #print("debug:", self.vtLayerMapping(self.vtLayer))
                                xVtLayer = self.vtLayerMapping(self.vtLayer)
                                Rect(xVtLayer, j.getBBox())
                            j.destroy()

                        # --FB layer option-- #
                        if self.FB_layer == "FB_1" and layerName == Layer("finBoundary", "fb24"):
                            Rect(Layer("finBoundary", "fb1"), j.getBBox())
                            j.destroy()

                        # -- CMD on off-- #
                        if self.createCMD == 'Off' and layerName == Layer('CMD'):
                            j.destroy()

                        # -- M0 on off-- #
                        if self.createM0 == 0 and layerName in [Layer('M0'), Layer('VD'), Layer('VD_Base')]:
                            j.destroy()

            # --vtLayer type Path or Rect-- #
            if self.vtLayer != "OFF" and self.vtStyle == "Rect":
                xVtLayer = self.vtLayerMapping(self.vtLayer)
                vtBox = Box(originX,originY,originX,originY).expandDir( Direction.NORTH, grY ).expandDir( Direction.EAST, grX )
                Rect(xVtLayer,vtBox)

            if self.nwStyle == "Rect":
                nwBox = Box(originX,originY,originX,originY).expandDir( Direction.NORTH, grY ).expandDir( Direction.EAST, grX )
                Rect(Layer("NW"),nwBox)

        else:
            # --FB_9-- #
            m0Track = ""
            minFinger = 2
            halfPolyPitch = polyPitch/2.0

            useCell = self.genDFBUseCellName("V","f",self.ringImpLayer, self.ODT)
            uniInst = Instance(useCell)
            ySize = uniInst.getBBox(ShapeFilter(Layer("prBoundary","boundary"))).getTop()
            xSize = uniInst.getBBox(ShapeFilter(Layer("prBoundary","boundary"))).getRight()
            uniInst.destroy()

            odCenter = 0.0

            # --calculate rowNum-- #
            rowNum = int((grY0-2*odCenter)/ySize)
            #print("line131 rowNum", rowNum)
            if rowNum <1 :
                rowNum = 1
            grY = rowNum*ySize + 2*odCenter
            #grX = grX0

            # --left vertical--#
            leftFinger  = self.grWidthFingerLeft
            rightFinger = self.grWidthFingerRight
            instLeft_e_refX = 0.0
            for r in range(0, rowNum):
                instLeft_e = InstanceArray(self.genDFBUseCellName("V","e",self.ringImpLayer, self.nextDFBcell(self.ODT, r%4)), xSize, ySize, 1, 1)
                poX = instLeft_e.getBBox(ShapeFilter(Layer("PO"))).getLeft()
                instLeft_e_refX = -1*poX - polyLen/2.0 - (leftFinger-minFinger)*polyPitch
                instLeft_e_refY = ySize*r
                instLeft_e.moveBy(instLeft_e_refX, instLeft_e_refY)
                lGrp.add(instLeft_e)

                instLeft_f_refX = instLeft_e.getBBox(ShapeFilter(Layer("prBoundary", "boundary"))).getRight()
                instLeft_f = InstanceArray(self.genDFBUseCellName("V","f",self.ringImpLayer, self.nextDFBcell(self.ODT, r%4)), xSize, ySize, 1, leftFinger-2).moveBy(instLeft_f_refX, instLeft_e_refY)
                lGrp.add(instLeft_f)

                instLeft_i_refX = instLeft_f.getBBox(ShapeFilter(Layer("prBoundary", "boundary"))).getRight()
                instLeft_i = InstanceArray(self.genDFBUseCellName("V","i",self.ringImpLayer, self.nextDFBcell(self.ODT, r%4)), xSize, ySize, 1, 1).moveBy(instLeft_i_refX, instLeft_e_refY)
                lGrp.add(instLeft_i)
            # --End of left vertical--#

            # --lowerLeft corner-- #
            botODT=self.horDFBcell(self.ODT, "bot",rowNum)
            instLowLeft_e = InstanceArray(self.genDFBUseCellName("C","e",self.ringImpLayer, botODT),xSize, ySize, 1, 1)
            bot_refY = -1*instLowLeft_e.getBBox(ShapeFilter(Layer("prBoundary", "boundary"))).getTop()
            instLowLeft_e.moveBy(instLeft_e_refX, bot_refY)
            llcGrp.add(instLowLeft_e)

            instLowLeft_f_refX = instLowLeft_e.getBBox(ShapeFilter(Layer("prBoundary", "boundary"))).getRight()
            instLowLeft_f = InstanceArray(self.genDFBUseCellName("C","f",self.ringImpLayer, botODT),xSize, ySize, 1, leftFinger-2).moveBy(instLeft_f_refX, bot_refY)
            llcGrp.add(instLowLeft_f)

            instLowLeft_i_refX = instLowLeft_f.getBBox(ShapeFilter(Layer("prBoundary", "boundary"))).getRight()
            instLowLeft_i = InstanceArray(self.genDFBUseCellName("C","i",self.ringImpLayer, botODT),xSize, ySize, 1, 1).moveBy(instLeft_i_refX, bot_refY)
            llcGrp.add(instLowLeft_i)

            # --upperLeft corner-- #
            topODT = self.horDFBcell(self.ODT, "top",rowNum)
            top_refY = lGrp.getBBox(ShapeFilter(Layer("prBoundary", "boundary"))).getTop()
            instUpLeft_e = InstanceArray(self.genDFBUseCellName("C","e",self.ringImpLayer, topODT),xSize, ySize, 1, 1).moveBy(instLeft_e_refX, top_refY)
            ulcGrp.add(instUpLeft_e)
            instUpLeft_f = InstanceArray(self.genDFBUseCellName("C","f",self.ringImpLayer, topODT),xSize, ySize, 1, leftFinger-2).moveBy(instLeft_f_refX, top_refY)
            ulcGrp.add(instUpLeft_f)
            instUpLeft_i = InstanceArray(self.genDFBUseCellName("C","i",self.ringImpLayer, topODT),xSize, ySize, 1, 1).moveBy(instLeft_i_refX, top_refY)
            ulcGrp.add(instUpLeft_i)

            # --top horizontal-- #
            crnPrbX = lGrp.getBBox(ShapeFilter(Layer("prBoundary", "boundary"))).getRight()
            colNum = int((grX0 - crnPrbX*2)/xSize)

            if colNum < 6:
                colNum = 6
            #Note : for positive "inerFgr"

            grX = colNum*xSize + 2*crnPrbX
            inerFgr = int(colNum-2.5*2)
            #print("line346 inerFgr = ", inerFgr)
            #print("line346 grX = ", grX)
            instTop_d = InstanceArray(self.genDFBUseCellName("H","d",self.ringImpLayer, topODT),xSize, ySize, 1, 1).moveBy(crnPrbX,top_refY)
            tGrp.add(instTop_d)
            instTop_i = InstanceArray(self.genDFBUseCellName("H","i",self.ringImpLayer, topODT),xSize, ySize, 1, 1).moveBy(crnPrbX+2*xSize,top_refY)
            tGrp.add(instTop_i)
            instTop_f = InstanceArray(self.genDFBUseCellName("H","f",self.ringImpLayer, topODT),xSize, ySize, 1, inerFgr).moveBy(crnPrbX+2.5*xSize,top_refY)
            instTop_di=tGrp.clone().mirrorY(grX/2.0)
            tGrp.add(instTop_f)
            tGrp.add(instTop_di)

            # --bottom horizontal-- #
            instBot_d = InstanceArray(self.genDFBUseCellName("H","d",self.ringImpLayer, botODT),xSize, ySize, 1, 1).moveBy(crnPrbX,bot_refY)
            bGrp.add(instBot_d)
            instBot_i = InstanceArray(self.genDFBUseCellName("H","i",self.ringImpLayer, botODT),xSize, ySize, 1, 1).moveBy(crnPrbX+2*xSize,bot_refY)
            bGrp.add(instBot_i)
            instBot_f = InstanceArray(self.genDFBUseCellName("H","f",self.ringImpLayer, botODT),xSize, ySize, 1, inerFgr).moveBy(crnPrbX+2.5*xSize,bot_refY)
            instBot_di=bGrp.clone().mirrorY(grX/2.0)
            bGrp.add(instBot_f)
            bGrp.add(instBot_di)

            # --upperRight corner-- #
            instUpRight_i = instUpLeft_i.clone().mirrorY(grX/2.0)
            ulcGrp.add(instUpRight_i)
            instUpRight_f_refX = instUpRight_i.getBBox(ShapeFilter(Layer("prBoundary","boundary"))).getRight()
            instUpRight_f = InstanceArray(self.genDFBUseCellName("C","f",self.ringImpLayer, topODT),xSize, ySize, 1, rightFinger-2).moveBy(instUpRight_f_refX, top_refY)
            ulcGrp.add(instUpRight_f)
            instUpRight_e_refX = instUpRight_f.getBBox(ShapeFilter(Layer("prBoundary","boundary"))).getRight()
            instUpRight_e = instUpLeft_e.clone().mirrorY(grX/2.0).moveBy((rightFinger-leftFinger)*xSize,0)
            ulcGrp.add(instUpRight_e)

            # --lowerRight corner-- #
            instLowRight_i = instLowLeft_i.clone().mirrorY(grX/2.0)
            lrcGrp.add(instLowRight_i)
            instLowRight_f_refX = instLowRight_i.getBBox(ShapeFilter(Layer("prBoundary","boundary"))).getRight()
            instLowRight_f = InstanceArray(self.genDFBUseCellName("C","f",self.ringImpLayer, botODT),xSize, ySize, 1, rightFinger-2).moveBy(instLowRight_f_refX, bot_refY)
            lrcGrp.add(instLowRight_f)
            instLowRight_e = instLowLeft_e.clone().mirrorY(grX/2.0).moveBy((rightFinger-leftFinger)*xSize,0)
            lrcGrp.add(instLowRight_e)

            # --right vertical-- #
            for r in range(0, rowNum):
                instRight_e = InstanceArray(self.genDFBUseCellName("V","e",self.ringImpLayer, self.nextDFBcell(self.ODT, r%4)), xSize, ySize, 1, 1)
                poX = instRight_e.getBBox(ShapeFilter(Layer("PO"))).getLeft()
                instRight_e_refX = -1*poX - polyLen/2.0 - (rightFinger-minFinger)*polyPitch
                instRight_e_refY = ySize*r
                instRight_e.moveBy(instRight_e_refX, instRight_e_refY)

                instRight_f_refX = instRight_e.getBBox(ShapeFilter(Layer("prBoundary", "boundary"))).getRight()
                instRight_f = InstanceArray(self.genDFBUseCellName("V","f",self.ringImpLayer, self.nextDFBcell(self.ODT, r%4)), xSize, ySize, 1, rightFinger-2).moveBy(instRight_f_refX, instRight_e_refY)

                instRight_i_refX = instRight_f.getBBox(ShapeFilter(Layer("prBoundary", "boundary"))).getRight()
                instRight_i = InstanceArray(self.genDFBUseCellName("V","i",self.ringImpLayer, self.nextDFBcell(self.ODT, r%4)), xSize, ySize, 1, 1).moveBy(instRight_i_refX, instRight_e_refY)

                instRight_e.mirrorY(grX/2.0)
                instRight_f.mirrorY(grX/2.0)
                instRight_i.mirrorY(grX/2.0)
                rGrp.add(instRight_e)
                rGrp.add(instRight_f)
                rGrp.add(instRight_i)
            # --End of right vertical--#

            # -- Apply origin offset to all groups --#
            for grp in [ulcGrp, urcGrp, llcGrp, lrcGrp, lGrp, rGrp, tGrp, bGrp]:
                grp.moveBy(originX, originY)

        # --stretch line-- #
        # Use originX, originY to place stretch line at correct location
        pointList  = [[originX, originY],[originX, grY+originY],[grX+originX, grY+originY], [grX+originX, originY], [originX, originY]]
        grPointList = ListConversion.listToPointList(pointList)
        if grPointList != PointList():
            line= Line(Layer("stretch","drawing"), grPointList)

    def checkPointListClosed (self, pointList):
        if pointList[0][0]==pointList[-1][0] and pointList[0][1] == pointList[-1][1]:
            closed = True
            pointList = pointList[1:]
            return 1
        else:
            closed = False
            pointList = pointList[:2]
            return 0

    def genUseCellName(self, CVH, efid, polyWidth, metTrack):
        cellHi = "H220"
        poStr = "L3"
        if polyWidth == "0.009":
            poStr = "L9"
        useCellName = "tsmcA14/HD_" + cellHi +"_MOS_R2_GR"+ CVH + efid + "_PSVT_" + poStr + "_W57_" + metTrack
        return useCellName

    def genDFBUseCellName(self, CVH, efid, np, odt):
        if CVH in ["C","H"]:
            rx = "R1"
            tapDmy = "DMY_"
            impTyp = "_PW"
            useCellName = "tsmcA14/DFB_H110_MOS_"+ rx + "_GR"+ CVH + efid + impTyp + tapDmy + "L3_W46_OD"+ odt+"_CP44"
        else :
            rx = "R2"
            tapDmy = "TAP_"
            if np =="NP": impTyp = "_NW"
            else:         impTyp = "_PW"

            useCellName = "tsmcA14/DFB_H110_MOS_"+ rx + "_GR"+ CVH + efid + impTyp + tapDmy + "L3_W46_OD"+ odt+"_CP44"

        return useCellName

    def nextDFBcell(self, firstOdt, resident):
        if   firstOdt == '12': nextCellList = ["12", "34", "56", "78"]
        elif firstOdt == '34': nextCellList = ["34", "56", "78", "12"]
        elif firstOdt == '56': nextCellList = ["56", "78", "12", "34"]
        elif firstOdt == '78': nextCellList = ["78", "12", "34", "56"]
        else: firstOdt = '12'
        return nextCellList[resident]

    def horDFBcell(self, odt, topBot, rowNum):
        #print("line393 rowNum", rowNum)
        topCellList = ["01", "03", "05", "07"]
        odtList     = ["12", "34", "56", "78"]
        botCellList = ["08", "02", "04", "06" ]
        j=0
        for i in odtList:
            if topBot=="bot" and odtList[j]==odt:
                botCell = botCellList[j]
                return botCell
            if topBot == "top" and odtList[j]==odt:
                resident = (j + rowNum%4 )%4
                topCell = topCellList[resident]
                return topCell
            j=j+1

    def removeLayersDef( self):
        # --remove layer list for FB_1-- #
        removeLayerList= [
            #Layer('finBoundary', 'fb24'),
            Layer('FB_24_OD'),
            Layer('FB_AN'),
            Layer('AN_M0_6T'),
            Layer('AN_M0_7T'),
            Layer('AN_M0_9T'),
            Layer('NON_FBI'),
            Layer('text')
        ]
        return removeLayerList

    def vtLayerMapping(self, vtOption):
        vtLayerDict = dict (
            NSVT   = Layer("VTS_N"),
            NLVT   = Layer("VTL_N"),
            NULVT  = Layer("VTUL_N"),
            NELVT  = Layer("VTEL_N"),
            NLVTLL = Layer("VTLN_LL"),
            NULVTLL= Layer("VTULN_LL"),
            NLCSVT = Layer("VTS_N"),
            NLCLVT  = Layer("VTL_N"),
            NLCULVT  = Layer("VTUL_N"),
            PSVT   = Layer("VTS_P"),
            PLVT   = Layer("VTL_P"),
            PULVT  = Layer("VTUL_P"),
            PELVT  = Layer("VTEL_P"),
            PLVTLL = Layer("VTLP_LL"),
            PULVTLL= Layer("VTULP_LL"),
            PLCSVT   = Layer("VTS_P"),
            PLCLVT  = Layer("VTL_P"),
            PLCULVT  = Layer("VTUL_P")
        )
        return vtLayerDict[vtOption]

class GR_NWell_CPO( main):
    createCutPoly = True
    ringImpLayer = "NP"
    createNW = True

class GR_PSub_CPO( main):
    createCutPoly = True
    ringImpLayer = "PP"
    createNW = False
