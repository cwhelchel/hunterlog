import * as React from 'react';
import Button from '@mui/material/Button';
import Stack from '@mui/material/Stack';
import Select from '@mui/material/Select';
import MenuItem from '@mui/material/MenuItem';
import Box from '@mui/material/Box';
import Stepper from '@mui/material/Stepper';
import StepLabel from '@mui/material/StepLabel';
import Step from '@mui/material/Step';
import DeleteForeverIcon from '@mui/icons-material/DeleteForever';
import KeyboardArrowRightIcon from '@mui/icons-material/KeyboardArrowRight';
import KeyboardArrowLeftIcon from '@mui/icons-material/KeyboardArrowLeft';

import { HlModal, HlModalContent, HlStyledBackdrop } from '../../../Common/Modals';
import { checkApiResponse2 } from '../../../Utilities/util';

import './ParkStatsModal.scss';
import LinearProgress from '@mui/material/LinearProgress';
import { Divider, Typography } from '@mui/material';
import CheckIcon from '@mui/icons-material/Check';
import { useMessageQueue } from '../../../MessageContext';

const PROGS = ["POTA", "WWFF", "SOTA", "WWBOTA"];

// update for Parcel builder. something broke these imports.
// see tsconfig.json for updates there to get these to work
const pota_step1 = new URL('../../../../assets/import_pota_1.png', import.meta.url);
const pota_step2 = new URL('../../../../assets/import_pota_2.png', import.meta.url);
const wwff_step1 = new URL('../../../../assets/import_wwff_1.png', import.meta.url);
const wwff_step2 = new URL('../../../../assets/import_wwff_2.png', import.meta.url);
const wwff_step3 = new URL('../../../../assets/import_wwff_3.png', import.meta.url);
const wwff_step4 = new URL('../../../../assets/import_wwff_4.png', import.meta.url);
const sota_step1 = new URL('../../../../assets/import_sota_1.png', import.meta.url);
const sota_step2 = new URL('../../../../assets/import_sota_2.png', import.meta.url);
const sota_step3 = new URL('../../../../assets/import_sota_3.png', import.meta.url);
const wwbota_step1 = new URL('../../../../assets/import_wwbota1.png', import.meta.url);
const wwbota_step2 = new URL('../../../../assets/import_wwbota2.png', import.meta.url);

export interface IParkStatsModalProps {
    isOpen: boolean,
    onClose: () => void,
}

export default function ParkStatsModal(props: IParkStatsModalProps) {
    const [importType, setImportType] = React.useState(0);
    const { addMessage } = useMessageQueue();
    const [files, setFiles] = React.useState<File[]>([]);
    const [activeStep, setActiveStep] = React.useState(0);
    const [steps, setSteps] = React.useState(potaSteps);
    const [progress, setProgress] = React.useState(0);
    const [isComplete, setIsComplete] = React.useState(false);
    // Create a ref for the hidden file input element
    const fileInputRef = React.useRef<HTMLInputElement>(null);

    const handleImport = () => {
        if (window.pywebview === undefined) {
            return;
        }

        if (importType == 0) {
            const reader = new FileReader();
            reader.onload = function (event) {
                if (event) {
                    const fileContents = event?.target?.result;
                    // this is POTA specific api call
                    const x = window.pywebview.api.imports.update_park_hunts_from_csv(fileContents);
                    x.then((r: string) => {
                        const x = checkApiResponse2(r, addMessage);
                        if (x.success) {
                            setIsComplete(true);
                            console.log(x.message);
                            setFiles([]);
                        }
                    });
                }
            };
            reader.readAsText(files[0]);
        } else {
            const reader = new FileReader();
            reader.onload = function (event) {
                if (event) {
                    const fileContents = event?.target?.result;
                    const prog = PROGS[importType];

                    const y = window.pywebview.api.imports.update_ref_hunts_from_prog_data(prog, fileContents);
                    y.then((r: string) => {
                        const x = checkApiResponse2(r, addMessage);
                        if (x.success) {
                            setIsComplete(true);
                            console.log(x.message);
                            setFiles([]);
                        }
                    });
                }
            };
            reader.readAsText(files[0]);
        }
    };

    const handleClose = () => {
        setIsComplete(false);
        props.onClose();
    }

    const handleDragStart = (ev: React.DragEvent<HTMLDivElement>): void => {
        const id = (ev.target as HTMLDivElement).id;
        ev.dataTransfer.setData("text/plain", id);
        //console.log(id);

    }

    const handleDragOver = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault(); // Allow dropping
    };

    const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
        e.preventDefault();
        setIsComplete(false);
        setProgress(0.0);

        // console.log(e);
        // console.log(e.target);
        // console.log(e.dataTransfer.files);

        const droppedFiles = e.dataTransfer.files;
        if (droppedFiles.length > 0) {
            const newFiles = Array.from(droppedFiles);
            setFiles([...newFiles]);
        }
    };

    function handleBrowseClick(e: React.MouseEvent<HTMLAnchorElement>) {
        e.preventDefault();
        // Trigger the hidden file input click
        fileInputRef.current?.click();
    }

    // Handle file selection via the browse button
    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files.length > 0) {
            const validFiles = Array.from(e.target.files);
            setFiles([...validFiles]);
            setIsComplete(false);
            e.target.value = ''; // allow change event to re-fire
        }
    };

    // eslint-disable-next-line @typescript-eslint/no-unused-vars
    function handleClearFiles(el: React.MouseEvent<HTMLButtonElement, MouseEvent>): void {
        setFiles([]);
    }

    const handleNext = () => {
        if (activeStep === steps.length - 1)
            return;
        const newActiveStep = activeStep + 1;
        setActiveStep(newActiveStep);
    };

    const handleBack = () => {
        if (activeStep == 0)
            return;
        setActiveStep((prevActiveStep) => prevActiveStep - 1);
    };

    // this is called from python back end
    function updateImportProgress(percentage: number) {
        setProgress(percentage);
    }

    React.useEffect(() => {
        if (files.length <= 0)
            return;

        const fn = files[0].name;
        if (fn.startsWith('hunter_parks'))
            setImportType(0);
        else if (fn.startsWith('logsearch'))
            setImportType(1);
        else if (fn.includes('_chaser_'))
            setImportType(2);
        else if (fn.startsWith('WWBOTA_Hunter_Log'))
            setImportType(3);
    }, [files]);

    React.useEffect(() => {
        setActiveStep(0);
        const s = availSteps[importType];
        setSteps(s);
    }, [importType]);

    React.useEffect(() => {
        if (!window.pywebview.state) {
            window.pywebview.state = {}
        }

        window.pywebview.state.updateImportProgress = updateImportProgress;

        setIsComplete(false);
        setProgress(0.0);
    }, []);

    return (
        <HlModal
            aria-labelledby="unstyled-modal-title"
            aria-describedby="unstyled-modal-description"
            open={props.isOpen}
            onClose={props.onClose}
            slots={{ backdrop: HlStyledBackdrop }}
            sx={{ overflowY: 'scroll' }}
        >
            <HlModalContent sx={{ width: '60%' }}>
                <h2 id="unstyled-modal-title" className="modal-title" style={{ display: 'flex' }}>
                    Import Park / Reference hunts
                    {/* <div style={{ marginLeft: 'auto', paddingTop: '5px' }}>
                        <Select
                            value={importType}
                            label="Import Type"
                            onChange={(e) => {
                                const x = e.target.value.toString();
                                const y = parseInt(x);
                                setImportType(y);
                            }}>
                            <MenuItem value={0}>POTA</MenuItem>
                            <MenuItem value={1}>WWFF</MenuItem>
                            <MenuItem value={2}>SOTA</MenuItem>
                        </Select>
                    </div> */}
                </h2>
                <Box sx={{ width: '100%' }}>
                    <Typography variant="subtitle1">
                        On this screen, you can import the hunt counts for various programs.
                        This will only effect the overall hunt counts for a given program&apos;s reference.
                        This is the number that is shown next to the reference column in the main spot grid.
                    </Typography>
                    <Divider />
                </Box>
                <Box sx={{ width: '100%' }} >
                    <Box sx={{ display: 'flex', alignItems: 'center', marginBottom: '5px', padding: '1px' }}>
                        <Typography variant="body2">
                            Select a SIG program in the dropdown to the right to get step-by-step instructions for downloading
                            and importing reference hunt counts. If you have the file from
                            the program website, you can drag and drop and the SIG should be auto-detected (as long as its named correctly).
                            <p>
                                Once the file is in place, click the Import button. Then click Close or Drag and Drop a new file to start over.
                            </p>
                        </Typography>
                        <div style={{ marginLeft: 'auto', paddingTop: '2px' }}>
                            <Select
                                value={importType}
                                label="Import Type"
                                onChange={(e) => {
                                    const x = e.target.value.toString();
                                    const y = parseInt(x);
                                    setImportType(y);
                                }}>
                                <MenuItem value={0}>POTA</MenuItem>
                                <MenuItem value={1}>WWFF</MenuItem>
                                <MenuItem value={2}>SOTA</MenuItem>
                                <MenuItem value={3}>WWBOTA</MenuItem>
                            </Select>
                        </div>
                    </Box>
                    <Box sx={{ padding: '2em', border: '1px dashed grey' }}>
                        <Stepper activeStep={activeStep} alternativeLabel>
                            {steps.map((label, index) => (
                                <Step
                                    key={label[0].toString()}
                                    completed={activeStep > index}>
                                    <StepLabel
                                        sx={{
                                            // Targets the label text when completed
                                            '& .MuiStepLabel-label.Mui-completed': {
                                                color: 'success.main',
                                                fontWeight: 600,
                                            },
                                            // Targets the step icon when completed (optional)
                                            '& .MuiStepIcon-root.Mui-completed': {
                                                color: 'success.main',
                                            },
                                        }}
                                    >
                                        {label[0].toString()}
                                    </StepLabel>
                                </Step>
                            ))}
                        </Stepper>
                        <React.Fragment>
                            <Box sx={{ display: 'flex', flexDirection: 'row', pt: 2 }}>
                                <Button
                                    color="inherit"
                                    disabled={activeStep === 0}
                                    onClick={handleBack}
                                    sx={{ mr: 1 }}
                                >
                                    <KeyboardArrowLeftIcon />
                                </Button>
                                <Box sx={{ flex: '1 1 auto' }} >
                                    <div className='step-info'>
                                        <Typography variant='body2' dangerouslySetInnerHTML={{ __html: steps[activeStep][1] }} />
                                        {steps[activeStep][2] &&
                                            <img className='step-img' src={steps[activeStep][2].toString()} />
                                        }
                                    </div>
                                </Box>
                                <Button onClick={handleNext} sx={{ mr: 1 }}>
                                    <KeyboardArrowRightIcon />
                                </Button>
                            </Box>
                        </React.Fragment>
                    </Box>
                </Box>

                {files.length == 0 && (
                    <>
                        <div id="drop-zone"
                            draggable={true}
                            onDragStart={handleDragStart}
                            onDragOver={handleDragOver}
                            onDrop={(e) => handleDrop(e)}>
                            Drag data files here or click&nbsp;
                            <a href="#" onClick={handleBrowseClick} target="_blank" rel="noopener noreferrer">browse</a>
                        </div>

                    </>
                )}

                {/* Hidden file input element */}
                <input
                    type="file"
                    ref={fileInputRef}
                    onChange={handleFileChange}
                    style={{ display: 'none' }}
                />

                {files.length > 0 && (
                    <div className="file-list">
                        <div className="file-list__container">
                            {files.map((file, index) => (
                                <div className="file-item" key={index}>
                                    <div className="file-info">
                                        {file.name}
                                    </div>
                                    <div className="file-actions">
                                        <Button onClick={handleClearFiles}>
                                            <DeleteForeverIcon />
                                        </Button>
                                    </div>
                                </div>
                            ))}
                        </div>
                    </div>
                )}
                <Stack direction={'row'} spacing={1} sx={{ 'align-items': 'stretch', 'justify-content': 'space-evenly' }} useFlexGap>
                    <Button fullWidth variant='contained' disabled={isComplete} onClick={handleImport}>Import</Button>
                    <Button fullWidth variant='contained' onClick={handleClose}>Close</Button>
                </Stack>
                <Box sx={{ width: '100%' }}>
                    <LinearProgress variant="determinate" value={progress} />
                    {isComplete && (
                        <Typography variant='h6'>
                            <CheckIcon />
                            Import Successful
                        </Typography>
                    )}
                </Box>
            </HlModalContent>
        </HlModal>
    );
}

const potaSteps = [
    ['Go to Stats on POTA website', 'Point your browser to <a href="https://pota.app" target="_blank">pota.app</a>, log into your user account, and click your user account in the top right corner. In the drop down menu click the My Stats menu item.', pota_step1],
    ['Download hunter_parks.csv', 'Click Export CSV button on your Hunter stats list. This will download the hunter_parks.csv file to your computer.', pota_step2],
    ['Drag & Drop', 'Drag and drop hunter_parks.csv file below and click the Import button', ''],
];

const wwffSteps = [
    ['Go to wwff website', 'Point your browser to <a href="https://wwff.co/" target="_blank">wwff.co</a>, log into your user account, and click LOGSEARCH in nav menu on top of screen.', wwff_step1],
    ['Enter logsearch parameters', 'In Logsearch Callsign, make sure your calls are correct and Hunter is selected and that All-Time is selected. Then click Search.', wwff_step2],
    ['Go to your QSOs', 'In Search Results, click QSOs button.', wwff_step3],
    ['Download logsearch.csv', 'Click large green Download button. This should download the logsearch.csv file to your computer. <i>You can see all your hunter WWFF qsos in the list below</i>', wwff_step4],
    ['Drag & Drop', 'Drag and drop logsearch.csv file below and click the Import button', ''],
];

const sotaSteps = [
    ['Go to SOTA website', 'Point your browser to <a href="https://sotadata.org.uk/" target="_blank">sotadata.co.uk</a>, log into your user account, and click Logs in nav menu on top of screen.', sota_step1],
    ['Go to your SOTA Logs', 'On this the next screen, click the blue Chaser button near the top.', sota_step2],
    ['Download logs', 'In Chaser Log screen, click blue Download complete log button.', sota_step3],
    ['Drag & Drop', 'Drag and drop downloaded csv file below and click the Import button', ''],
];

const bunkerSteps = [
    ['Go to WWBOTA website', 'Point your browser to <a href="https://wwbota.net/wwlog/" target="_blank">wwbota.net/wwlog/</a>, log into your user account, and click View Hunter Log button.', wwbota_step1],
    ['Download logs', 'On the popup screen, click Download CSV.', wwbota_step2],
    ['Drag & Drop', 'Drag and drop downloaded csv file below and click the Import button', ''],
];

const availSteps = [potaSteps, wwffSteps, sotaSteps, bunkerSteps];