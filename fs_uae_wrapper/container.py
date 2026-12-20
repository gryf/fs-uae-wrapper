"""
Run fs-uae with harddrives in Virtual PC format.
"""
import logging
import os

from fs_uae_wrapper import base, utils

CONTAINER_TYPES = {'vpc': 'vhd'}


class Wrapper(base.ArchiveBase):
    """
    Class for performing extracting archive, copying emulator files, and
    cleaning it back again
    """

    def __init__(self, conf_file, fsuae_options, configuration):
        super(Wrapper, self).__init__(conf_file, fsuae_options, configuration)
        self.archive_type = None

    def run(self):
        """
        Main function which accepts configuration file for FS-UAE
        It will do as follows:
            - extract base image and archive file
            - copy configuration
            - run the emulation
        """
        logging.debug("run")
        if not super().run():
            return False

        if not self._extract():
            return False

        if not self._copy_conf():
            return False

        if not self._run_emulator():
            return False

        return self.convert_containers()

    def _validate_options(self):
        """
        Check if there is mandatory WHDLoad container type set, and there is
        at least single harddisk image of declared type defined.
        """
        if not self.all_options.get('wrapper_container_type'):
            logging.error("wrapper_container_type is not set in "
                          "configuration, exiting.")
            return False

        conttype = self.all_options['wrapper_container_type']
        ext = CONTAINER_TYPES[conttype]

        count = 0
        for x in range(100):
            if self.all_options.get(f'hard_drive_{x}'):
                if self.all_options[f'hard_drive_{x}'].lower().endswith(ext):
                    count += 1

        if count > 2:
            logging.error(f'There are configured {count} disks, while there '
                          f'can be max two disks attached to the IDE, '
                          f'exiting.')
            return False

        if count == 0:
            logging.error('No disk images has been found in configuration or '
                          'passed through command line. Exiting.')
            return False
        return True

    def _extract(self):
        """convert container images to raw devices"""
        ctype = self.all_options['wrapper_container_type']
        ext = CONTAINER_TYPES[ctype]

        curdir = os.path.abspath('.')
        os.chdir(self.dir)

        self._containers = {}

        for x in range(100):
            if self.all_options.get(f'hard_drive_{x}'):
                cfile = self.all_options[f'hard_drive_{x}']

                if cfile.lower().endswith(ext):
                    cfile = os.path.join(curdir, cfile)
                    if not os.path.exists(cfile):
                        logging.error(f"File '{cfile}' doesn't exists, "
                                      f"exiting")
                        return False

                    if f'hard_drive_{x}_controller' not in self.all_options:
                        self.fsuae_options[f'hard_drive_{x}'
                                           f'_controller'] = 'ide0'

                    result = utils.extract_vhd(cfile, os.path.basename(cfile))
                    if not result:
                        return False
                    rawfile = os.path.join(self.dir, os.path.basename(cfile))
                    self.fsuae_options[f'hard_drive_{x}'] = rawfile
                    self._containers[cfile] = rawfile

        os.chdir(curdir)
        return True

    def convert_containers(self):
        """Convert container back to the original place"""
        for cfile, rawfile in self._containers.items():
            if not utils.create_vhd(rawfile, cfile):
                return False
        return True
