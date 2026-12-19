from abc import ABC, abstractmethod


class ICat(ABC):
    '''
    Interface class for the CAT control methods hunterlog will use.
    '''

    @abstractmethod
    def init_cat(self, **kwargs):
        '''
        Initializes the CAT control interface.

        :param: kwargs: dict of variable number of args needed for 
                        the CAT interface
        '''
        raise NotImplementedError

    @property
    @abstractmethod
    def is_online(self) -> bool:
        ''' 
        Get status of CAT control object.

        :returns: true if status good, online, and ready for use.
        '''
        raise NotImplementedError

    @abstractmethod
    def set_mode(self, mode: str) -> bool:
        '''
        Sets the radios mode using the supplied string.

        mode: str: mode string (CW, USB, CW-U, USB-D)

        returns True on success
        '''
        raise NotImplementedError

    @abstractmethod
    def set_vfo(self, freq_Hz: str) -> bool:
        '''
        Sets the radios VFO frequency frequency string.

        freq_Hz: str: Frequency in Hz supplied as a string

        returns True on success
        '''
        raise NotImplementedError
    
    @abstractmethod
    def get_vfo(self) -> str:
        '''
        Gets the radio's VFO frequency value.

        :returns: str: Frequency in hz 
        '''
        raise NotImplementedError

    @abstractmethod
    def get_ptt(self) -> bool:
        raise NotImplementedError

    @abstractmethod
    def set_cw_speed(self, speed_wpm: int):
        raise NotImplementedError

    @abstractmethod
    def get_s_meter_dbm(self) -> float:
        '''Returns S-Meter reading as a dBm float of -127dBm to -13dBm [S0...S9+60]'''
        raise NotImplementedError

    @abstractmethod
    def get_swr(self) -> float:
        '''Returns SWR as a float with a min value of 1.0'''
        raise NotImplementedError
