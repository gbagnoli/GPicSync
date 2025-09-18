#!/usr/bin/python
# -*- coding: utf-8 -*-

###############################################################################
#
# Developer: francois.schnell   francois.schnell@gmail.com
#                               http://francois.schnell.free.fr
#
# Contributors, see: https://github.com/metadirective/GPicSync/graphs/contributors
#
# This script is released under the GPL license version 2 license
#
###############################################################################

"""
GPicSync is a geolocalisation tool to synchronise data from a GPS and a camera.
USAGE (preparation):
- Synchronize the time on your GPS and camera.
- Leave your GPS always ON (taking a track log) when outdoor
- After coming back extract the track-log of the day in your GPS and save it as
 a .gpx file(with a freeware like easygps on windows or another software)

USAGE (command line):
---------------------

python gpicsync.py -d myfoderWithPictures -g myGpxFile.gpx -o UTCoffset

For more options type gpicsync.py --help
"""

import datetime

import pytz

from .geoexif import GeoExif
from .gpx import Gpx


class GpicSync(object):
    """
    A class to manage the geolocalisation from a .gpx file.
    """

    def __init__(
        self,
        gpxFile,
        tcam_l="00:00:00",
        tgps_l="00:00:00",
        UTCoffset=0,
        timezone=None,
        dateProcess=True,
        timerange=3600,
        backup=True,
        interpolation=False,
    ):
        """Extracts data from the gpx file and compute local offset duration"""
        myGpx = Gpx(gpxFile)
        self.track = myGpx.extract()
        # print self.track
        self.localOffset = 0  # default time offset between camera and GPS
        self.dateCheck = dateProcess
        self.UTCoffset = UTCoffset * 3600
        tcam_l = int(tcam_l[0:2]) * 3600 + int(tcam_l[3:5]) * 60 + int(tcam_l[6:8])
        tgps_l = int(tgps_l[0:2]) * 3600 + int(tgps_l[3:5]) * 60 + int(tgps_l[6:8])
        self.timerange = timerange
        if timezone is not None:
            self.timezone = pytz.timezone(timezone)
            self.UTCoffset = 0
        else:
            self.timezone = None
        self.localOffset = tcam_l - tgps_l + self.UTCoffset
        self.backup = backup
        self.interpolation = interpolation

    def syncPicture(self, picture):
        """
        Find the nearest trackpoint from the recorded time in the picture.
        This method returns now a list [response,latitude,longitude]
        where 'response' is the general reslult to be show to the user
        latitude and longitude are strings (+- decimal degrees) to be use
        by other part of the program calling this method.
        """
        pic = GeoExif(picture)
        picDateTimeSize = pic.readDateTimeSize()
        if picDateTimeSize[0] == "nodate":
            return [
                " : WARNING: DIDN'T GEOCODE, no Date/Time Original in this picture.",
                "",
            ]

        # create a proper datetime object (self.shot_datetime)
        pict = (picDateTimeSize[0] + ":" + picDateTimeSize[1]).split(":")
        # print ">>> picture original date/time from EXIF: ",pict
        self.pic_datetime = datetime.datetime(
            int(pict[0]),
            int(pict[1]),
            int(pict[2]),
            int(pict[3]),
            int(pict[4]),
            int(pict[5]),
        )
        # print ">>> self.pic_datetime (from picture EXIF): ",self.pic_datetime
        self.pic_datetimeUTC = self.pic_datetime - datetime.timedelta(
            seconds=self.localOffset
        )
        if self.timezone:
            self.pic_datetimeUTC = (
                self.timezone.localize(self.pic_datetimeUTC)
                .astimezone(pytz.utc)
                .replace(tzinfo=None)
            )
        # print ">>> self.pic_datetimeUTC (time corrected if offset):",self.pic_datetimeUTC

        self.shotTime = picDateTimeSize[1]
        self.shotDate = picDateTimeSize[0].replace(":", "-")
        self.timeStamp = self.shotDate + "T" + picDateTimeSize[1]
        self.picWidth = picDateTimeSize[2]
        self.picHeight = picDateTimeSize[3]
        latitude = ""
        longitude = ""
        elevation = ""
        # print "Picture shotTime was", self.shotTime
        tpic_tgps_l = 864000  # will try  match a pic within 864000 seconds (10 days)

        if len(self.track) == 0:
            return [
                (" : WARNING: DIDN'T GEOCODE, ")
                + ("no track points found - ")
                + self.shotDate
                + "-"
                + self.shotTime,
                "",
                "",
                self.picWidth,
                self.picHeight,
                elevation,
            ]

        for n, rec in enumerate(self.track):
            delta_datetime = self.pic_datetimeUTC - rec["datetime"]
            rec["tpic_tgps_l"] = delta_datetime.days * 86400 + delta_datetime.seconds
            if abs(rec["tpic_tgps_l"]) < tpic_tgps_l:
                N = n
                tpic_tgps_l = abs(rec["tpic_tgps_l"])
                latitude, longitude, elevation = rec["lat"], rec["lon"], rec["ele"]
                if float(latitude) > 0:
                    latRef = "N"
                else:
                    latRef = "S"
                if float(longitude) > 0:
                    longRef = "E"
                else:
                    longRef = "W"

        if self.interpolation and self.track[N] != 0:
            try:
                # print ">>> N (nearest trackpoint) in GPX list is index = ",N
                # print ">>> Trackpoint N Latitude= ", latitude," Longitude= ",longitude

                if (
                    self.track[N]["tpic_tgps_l"] * self.track[N + 1]["tpic_tgps_l"]
                ) <= 0:
                    M = N + 1
                    # print ">>> Chose point M=N+1 as second nearest valid trackpoint for interpolation"
                elif (
                    self.track[N]["tpic_tgps_l"] * self.track[N + 1]["tpic_tgps_l"]
                ) > 0:
                    M = N - 1
                    # print ">>> Chose point M=N-1 as second nearest valid trackpoint for interpolation"

                dLonNM = float(self.track[M]["lon"]) - float(self.track[N]["lon"])
                dLatNM = float(self.track[M]["lat"]) - float(self.track[N]["lat"])
                # print ">>> dLonNM= ",dLonNM,"dLatNM= ",dLatNM
                ratio = abs(float(self.track[N]["tpic_tgps_l"])) / (
                    abs(self.track[N]["tpic_tgps_l"])
                    + abs(self.track[M]["tpic_tgps_l"])
                )
                # print ">>> ratio= ",ratio
                latitude = float(latitude) + ratio * dLatNM
                longitude = float(longitude) + ratio * dLonNM
                if float(latitude) > 0:
                    latRef = "N"
                else:
                    latRef = "S"
                if float(longitude) > 0:
                    longRef = "E"
                else:
                    longRef = "W"
                latitude = str(latitude)
                longitude = str(longitude)
            except Exception:
                print(
                    "Had a problem with interpolation tuning, probably the time\
                of the picture is off the time of the track"
                )

        if latitude != "" and longitude != "" and (tpic_tgps_l < self.timerange):
            print(
                "Writing best lat./long. match to pic. EXIF -->",
                latitude,
                latRef,
                longitude,
                longRef,
                "with tpic-tgps=",
                tpic_tgps_l,
                "seconds\n",
            )
            pic.writeLatLong(
                latitude, longitude, latRef, longRef, self.backup, elevation
            )
            return [
                ("taken ")
                + self.shotDate
                + "-"
                + self.shotTime
                + ", "
                + ("writing best latitude/longitude match to picture: ")
                + latRef
                + " "
                + latitude
                + " ,"
                + longRef
                + " "
                + longitude
                + " :"
                + (" time difference (s)= ")
                + str(int(tpic_tgps_l)),
                latitude,
                longitude,
                self.picWidth,
                self.picHeight,
                self.timeStamp,
                elevation,
            ]
        else:
            print("Didn't find any picture for this day or timerange")
            if tpic_tgps_l != 86400:
                return [
                    (" : WARNING: DIDN'T GEOCODE, ")
                    + ("no track point below the maximum time range ")
                    + "( "
                    + str(self.timerange)
                    + " s) : "
                    + self.shotDate
                    + "-"
                    + self.shotTime
                    + (" time difference (s)= ")
                    + str(int(tpic_tgps_l))
                    + "\n"
                    + ("For information nearest trackpoint was at lat=")
                    + latitude
                    + (" long=")
                    + longitude,
                    "",
                    "",
                    self.picWidth,
                    self.picHeight,
                    elevation,
                ]
            else:
                return [
                    (" : WARNING: DIDN'T GEOCODE, ")
                    + ("no track point at this picture date ")
                    + self.shotDate
                    + "-"
                    + self.shotTime,
                    "",
                    "",
                    self.picWidth,
                    self.picHeight,
                    elevation,
                ]
