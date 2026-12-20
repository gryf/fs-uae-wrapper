import os
import shutil
from tempfile import mkdtemp
from unittest import TestCase, mock

from fs_uae_wrapper import container, utils


class TestContainer(TestCase):

    def setUp(self):
        self.dirname = mkdtemp()
        self.curdir = os.path.abspath(os.curdir)
        os.chdir(self.dirname)

    def tearDown(self):
        os.chdir(self.curdir)
        try:
            shutil.rmtree(self.dirname)
        except OSError:
            pass

    def test_validate_options_no_container_type(self):
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        self.assertFalse(wrapper._validate_options())

        wrapper.all_options = {'wrapper_container_type': ''}
        self.assertFalse(wrapper._validate_options())

    def test_validate_options_no_matching_drive(self):
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        wrapper.all_options = {'wrapper_container_type': 'vpc',
                               'hard_drive_0': 'image.img'}
        self.assertFalse(wrapper._validate_options())

    def test_validate_options_with_matching_drive(self):
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        wrapper.all_options = {'wrapper_container_type': 'vpc',
                               'hard_drive_0': 'image.img',
                               'hard_drive_1': 'image.vhd'}
        self.assertTrue(wrapper._validate_options())

        # extension check should be case insensitive
        wrapper.all_options['hard_drive_1'] = 'image.VHD'
        self.assertTrue(wrapper._validate_options())

    def test_validate_options_with_two_drives(self):
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        wrapper.all_options = {'wrapper_container_type': 'vpc',
                               'hard_drive_0': 'image1.vhd',
                               'hard_drive_1': 'image2.vhd',
                               'hard_drive_2': 'floppy.img'}
        self.assertTrue(wrapper._validate_options())

    def test_validate_options_too_many_drives(self):
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        wrapper.all_options = {'wrapper_container_type': 'vpc',
                               'hard_drive_0': 'image1.vhd',
                               'hard_drive_1': 'image2.vhd',
                               'hard_drive_2': 'image3.vhd'}
        self.assertFalse(wrapper._validate_options())

    @mock.patch('fs_uae_wrapper.base.ArchiveBase.run')
    def test_run_base_run_fail(self, run):
        run.return_value = False
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        self.assertFalse(wrapper.run())

    @mock.patch('fs_uae_wrapper.container.Wrapper._extract')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase.run')
    def test_run_extract_fail(self, run, extract):
        run.return_value = True
        extract.return_value = False
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        self.assertFalse(wrapper.run())

    @mock.patch('fs_uae_wrapper.base.ArchiveBase._copy_conf')
    @mock.patch('fs_uae_wrapper.container.Wrapper._extract')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase.run')
    def test_run_copy_conf_fail(self, run, extract, copy_conf):
        run.return_value = True
        extract.return_value = True
        copy_conf.return_value = False
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        self.assertFalse(wrapper.run())

    @mock.patch('fs_uae_wrapper.base.ArchiveBase._run_emulator')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase._copy_conf')
    @mock.patch('fs_uae_wrapper.container.Wrapper._extract')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase.run')
    def test_run_emulator_fail(self, run, extract, copy_conf, run_emulator):
        run.return_value = True
        extract.return_value = True
        copy_conf.return_value = True
        run_emulator.return_value = False
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        self.assertFalse(wrapper.run())

    @mock.patch('fs_uae_wrapper.container.Wrapper.convert_containers')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase._run_emulator')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase._copy_conf')
    @mock.patch('fs_uae_wrapper.container.Wrapper._extract')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase.run')
    def test_run_convert_containers_fail(self, run, extract, copy_conf,
                                         run_emulator, convert):
        run.return_value = True
        extract.return_value = True
        copy_conf.return_value = True
        run_emulator.return_value = True
        convert.return_value = False
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        self.assertFalse(wrapper.run())

    @mock.patch('fs_uae_wrapper.container.Wrapper.convert_containers')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase._run_emulator')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase._copy_conf')
    @mock.patch('fs_uae_wrapper.container.Wrapper._extract')
    @mock.patch('fs_uae_wrapper.base.ArchiveBase.run')
    def test_run_success(self, run, extract, copy_conf, run_emulator,
                         convert):
        run.return_value = True
        extract.return_value = True
        copy_conf.return_value = True
        run_emulator.return_value = True
        convert.return_value = True
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        self.assertTrue(wrapper.run())
        convert.assert_called_once_with()

    @mock.patch('os.chdir')
    @mock.patch('os.path.exists')
    def test_extract_nonexistent_image(self, exists, chdir):
        exists.return_value = False
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        wrapper.dir = self.dirname
        wrapper.all_options = {'wrapper_container_type': 'vpc',
                               'hard_drive_0': 'fakefilename.vhd'}
        self.assertFalse(wrapper._extract())

    @mock.patch('fs_uae_wrapper.utils.extract_vhd')
    @mock.patch('os.chdir')
    @mock.patch('os.path.exists')
    def test_extract_extraction_failed(self, exists, chdir, extract_vhd):
        exists.return_value = True
        extract_vhd.return_value = False
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        wrapper.dir = self.dirname
        wrapper.all_options = {'wrapper_container_type': 'vpc',
                               'hard_drive_0': 'fakefilename.vhd'}
        self.assertFalse(wrapper._extract())
        self.assertEqual(wrapper.fsuae_options['hard_drive_0_controller'],
                         'ide0')

    @mock.patch('fs_uae_wrapper.utils.extract_vhd')
    @mock.patch('os.chdir')
    @mock.patch('os.path.exists')
    def test_extract_success(self, exists, chdir, extract_vhd):
        exists.return_value = True
        extract_vhd.return_value = True
        wrapper = container.Wrapper(
            'Config.fs-uae', utils.CmdOption(),
            {'wrapper_container_type': 'vpc',
             'hard_drive_0': 'game.vhd',
             'hard_drive_1': 'floppy.img',
             'hard_drive_2': 'other.VHD',
             'hard_drive_2_controller': 'ide1'})
        wrapper.dir = self.dirname
        self.assertTrue(wrapper._extract())

        curdir = os.path.abspath('.')
        game_cfile = os.path.join(curdir, 'game.vhd')
        game_raw = os.path.join(self.dirname, 'game.vhd')
        other_cfile = os.path.join(curdir, 'other.VHD')
        other_raw = os.path.join(self.dirname, 'other.VHD')

        extract_vhd.assert_any_call(game_cfile, 'game.vhd')
        extract_vhd.assert_any_call(other_cfile, 'other.VHD')
        self.assertEqual(extract_vhd.call_count, 2)
        self.assertEqual(wrapper.fsuae_options['hard_drive_0'], game_raw)
        self.assertEqual(wrapper.fsuae_options['hard_drive_0_controller'],
                         'ide0')
        self.assertEqual(wrapper.fsuae_options['hard_drive_2'], other_raw)
        self.assertEqual(wrapper.all_options['hard_drive_2_controller'],
                         'ide1')
        self.assertNotIn('hard_drive_2_controller', wrapper.fsuae_options)
        self.assertNotIn('hard_drive_1', wrapper.fsuae_options)
        self.assertDictEqual(wrapper._containers,
                             {game_cfile: game_raw,
                              other_cfile: other_raw})

    @mock.patch('fs_uae_wrapper.utils.create_vhd')
    def test_convert_containers_failed(self, create_vhd):
        create_vhd.return_value = False
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        wrapper._containers = {'original.vhd': 'raw.vhd'}
        self.assertFalse(wrapper.convert_containers())
        create_vhd.assert_called_once_with('raw.vhd', 'original.vhd')

    @mock.patch('fs_uae_wrapper.utils.create_vhd')
    def test_convert_containers_success(self, create_vhd):
        create_vhd.return_value = True
        wrapper = container.Wrapper('Config.fs-uae', utils.CmdOption(), {})
        wrapper._containers = {'original1.vhd': 'raw1.vhd',
                               'original2.vhd': 'raw2.vhd'}
        self.assertTrue(wrapper.convert_containers())
        create_vhd.assert_any_call('raw1.vhd', 'original1.vhd')
        create_vhd.assert_any_call('raw2.vhd', 'original2.vhd')
        self.assertEqual(create_vhd.call_count, 2)
