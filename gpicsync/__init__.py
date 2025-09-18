import fnmatch
import os
import sys
from optparse import OptionParser

from .gpicsync import GpicSync


def getFileList(dir_):
    for fileName in sorted(os.listdir(dir_)):
        if (
            fnmatch.fnmatch(fileName, "*.JPG")
            or fnmatch.fnmatch(fileName, "*.jpg")
            or fnmatch.fnmatch(fileName, "*.TIF")
            or fnmatch.fnmatch(fileName, "*.tif")
            or fnmatch.fnmatch(fileName, "*.CR2")
            or fnmatch.fnmatch(fileName, "*.cr2")
            or fnmatch.fnmatch(fileName, "*.CRW")
            or fnmatch.fnmatch(fileName, "*.crw")
            or fnmatch.fnmatch(fileName, "*.NEF")
            or fnmatch.fnmatch(fileName, "*.nef")
            or fnmatch.fnmatch(fileName, "*.PEF")
            or fnmatch.fnmatch(fileName, "*.pef")
            or fnmatch.fnmatch(fileName, "*.RAW")
            or fnmatch.fnmatch(fileName, "*.raw")
            or fnmatch.fnmatch(fileName, "*.ORF")
            or fnmatch.fnmatch(fileName, "*.orf")
            or fnmatch.fnmatch(fileName, "*.DNG")
            or fnmatch.fnmatch(fileName, "*.dng")
            or fnmatch.fnmatch(fileName, "*.RAF")
            or fnmatch.fnmatch(fileName, "*.raf")
            or fnmatch.fnmatch(fileName, "*.MRW")
            or fnmatch.fnmatch(fileName, "*.mrw")
        ):
            yield fileName, dir_ + "/" + fileName


def main():
    parser = OptionParser()
    parser.add_option(
        "-d",
        "--directory",
        dest="dir",
        help="Directory containing the pictures. Expl. mypictures",
    )
    parser.add_option(
        "-g",
        "--gpx",
        dest="gpx",
        help="Path to the gpx file. Expl. mypicture/tracklog.gpx",
    )
    parser.add_option(
        "-o",
        "--offset",
        dest="offset",
        help="A positive or negative number to indicate offset hours\
    to the greenwich meridian (East positive, West negative, 1 for France)",
    )
    parser.add_option(
        "-z",
        "--timezone",
        dest="timezone",
        help="A Time Zone name in which the photos have been taken (Europe/Paris for France).",
    )
    parser.add_option(
        "--tcam",
        dest="tcam",
        help="Actual time of the camera only if it was out of sync with the gps \
     Expl. 09:34:02",
    )
    parser.add_option(
        "--tgps",
        dest="tgps",
        help="Actual time of the GPS only if it was out of sync with the \
            camera Expl. 10:06:00",
    )
    parser.add_option(
        "--time-range",
        dest="timerange",
        help="Max time gap in seconds between photo timestamp and a candidate \
     location's timestamp - by default considers only locations within 1h \
     (3600s) of the photo timestamp",
    )

    (options, args) = parser.parse_args()

    if options.tcam is None:
        options.tcam = "00:00:00"
    if options.tgps is None:
        options.tgps = "00:00:00"
    if options.offset is not None and options.timezone is not None:
        print(
            "You cannot specify both timezone and offset. Please choose one.",
            file=sys.stderr,
        )
        sys.exit(1)
    if options.offset is None:
        options.offset = 0
    if options.dir is None:
        options.dir = "."
    if options.gpx is None:
        print("I need a .gpx file", file=sys.stderr)
        sys.exit(1)
    if options.timerange is None:
        options.timerange = 3600
    options.gpx = [options.gpx]
    print("\nEngage processing using the following arguments ...\n")
    print("-Directory containing the pictures:", options.dir)
    print("-Path to the gpx file:", options.gpx)
    if options.timezone:
        print("-Time Zone name:", options.timezone)
    else:
        print("-UTC Offset (hours):", options.offset)
    print("-- Camera local display time:", options.tcam)
    print("-- GPS local display time:", options.tgps)
    print("\n")

    geo = GpicSync(
        gpxFile=options.gpx,
        tcam_l=options.tcam,
        tgps_l=options.tgps,
        UTCoffset=float(options.offset),
        timerange=int(options.timerange),
        timezone=options.timezone,
    )

    files = list(getFileList(options.dir))

    for fileName, filePath in files:
        print("\nFound fileName ", fileName, " Processing now ...")
        geo.syncPicture(filePath)[0]
    print("Finished")
