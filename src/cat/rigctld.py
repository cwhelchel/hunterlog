import socket
from cat.icat import ICat
import logging as L


logger = L.getLogger(__name__)


class rigctld(ICat):

    def init_cat(self, **kwargs):
        '''
        Initializes the RIGCTLD CAT control interface.

        :param: **kwargs
            keywords required:
                host = string ip address
                port = integer port number
        '''
        self.host = kwargs['host']
        self.port = kwargs['port']

        try:
            self.socket = socket.socket()
            self.socket.settimeout(0.5)
            self.socket.connect((self.host, self.port))
            logger.info(f"Connected to rigctrld - {self.host}:{self.port}")
            self.online = True
        except (socket.timeout, socket.error) as e:
            self.socket = None
            self.online = False
            logger.warning("init_cat", exc_info=e)

    @property
    def is_online(self) -> bool:
        return self.online

    def set_mode(self, mode: str) -> bool:
        """sets the radios mode"""
        if self.socket:
            try:
                self.socket.send(bytes(f"M {mode} -1\n", "utf-8"))
                _ = self.socket.recv(1024).decode().strip()
                return True
            except socket.error as e:
                self.online = False
                logger.debug("set_mode", exc_info=e)
                self.socket = None
                return False

        self.init_cat(host=self.host, port=self.port)
        return False

    def set_vfo(self, freq: str) -> bool:
        """sets the radios vfo"""
        if self.socket:
            try:
                self.socket.send(bytes(f"F {freq}\n", "utf-8"))
                _ = self.socket.recv(1024).decode().strip()
                return True
            except socket.timeout as timeout:
                logger.warning("set_vfo timed out", exc_info=timeout)
                return False
            except socket.error as e:
                self.online = False
                logger.debug("set_vfo", exc_info=e)
                self.socket = None
                return False

        self.init_cat(host=self.host, port=self.port)
        return False

    def get_vfo(self) -> str:
        '''
        Gets the radios vfo frequency in hz

        :returns: fx in hz or empty str on error
        '''
        if self.socket:
            try:
                self.socket.send(bytes(f"f\n", "utf-8"))
                fx = self.socket.recv(1024).decode().strip()
                logger.debug(f"got freq {fx}")
                return fx
            except socket.error as e:
                self.online = False
                logger.debug("get_vfo", exc_info=e)
                self.socket = None
                return "0"

    def get_ptt(self):
        """Returns ptt state via rigctld"""
        if self.socket:
            try:
                self.socket.send(b"t\n")
                ptt = self.socket.recv(1024).decode()
                logger.debug("%s", ptt)
                ptt = ptt.strip()
                logger.debug(f'get_ptt -> {ptt}')
                return ptt
            except socket.error as exception:
                self.online = False
                logger.debug("%s", exception)
                self.socket = None
        return False

    def set_cw_speed(self, speed_wpm: int):
        if self.socket:
            try:
                payload = bytes(f"L KEYSPD {speed_wpm}\n", "utf-8")
                logger.debug(f"cw speed cmd: {payload}")
                self.socket.send(payload)
                _ = self.socket.recv(1024).decode().strip()
            except socket.error as exception:
                self.online = False
                logger.warning("set_cw_speed exception: %s", exception)
                self.socket = None
        return False

    def get_s_meter_dbm(self) -> float:
        '''Returns S-Meter reading as a dBm float of -127dBm to -13dBm [S0...S9+60]'''
        dBm_f = 0.0
        if self.socket:
            try:
                # read value is db over S9. 0=S9, +20 = S9+20 and -54=S0
                self.socket.send(bytes(f"l STRENGTH\n", "utf-8"))
                dBm_str = self.socket.recv(1024).decode().strip()

                # -73 for hf, not vhf (-93) but we dont have freq here
                dBm_f = float(dBm_str) - 73 
            except socket.error as e:
                self.online = False
                logger.warning("socket error", exc_info=e)
                self.socket = None
            except Exception as ex:
                logger.error('error getting smeter', exc_info=ex)
                
        return dBm_f
        

    def get_swr(self) -> float:
        '''Returns SWR as a float with a min value of 1.0'''
        swr_f = 1.0
        if self.socket:
            try:
                # read value is a floating pont like 1.25 for 1.25:1 swr
                self.socket.send(bytes(f"l SWR\n", "utf-8"))
                swr_str = self.socket.recv(1024).decode().strip()
                swr_f = float(swr_str)
            except socket.error as e:
                self.online = False
                logger.warning("socket error", exc_info=e)
                self.socket = None
            except Exception as ex:
                logger.error('error getting swr', exc_info=ex)
                
        return swr_f
