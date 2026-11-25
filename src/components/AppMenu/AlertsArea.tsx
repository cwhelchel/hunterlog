/* eslint-disable @typescript-eslint/no-explicit-any */
import * as React from 'react';

import { useAppContext } from '../AppContext';
import { Box, Button, IconButton, MobileStepper } from '@mui/material';
import './AlertsArea.scss';
import { KeyboardArrowLeft, KeyboardArrowRight } from '@mui/icons-material';
import InfoOutlinedIcon from '@mui/icons-material/InfoOutlined';
import CloseIcon from '@mui/icons-material/Close';
import SnoozeIcon from '@mui/icons-material/Snooze';
import { checkApiResponse2 } from '../Utilities/util';
import FreqButton from '../SpotViewer/FreqButton';
import { useMessageQueue } from '../MessageContext';

// Update the Button's color options to include an alert option
declare module '@mui/material/IconButton' {
    interface IconButtonPropsColorOverrides {
        alert: true;
    }
}

interface AlertData {
    title: string,
    msg: string,
    alertId: number,
    spotId: number,
    freq: string,
    mode: string
}

export default function AlertsArea() {
    const { contextData, setData } = useAppContext();
    const { addMessage } = useMessageQueue();
    const [alertHidden, setAlertHidden] = React.useState(true);
    const [alerts, setAlerts] = React.useState<AlertData[]>([]);

    function handleAlertClose(event: any) {
        const step = activeStep;

        let y = [...alerts];
        y.splice(step, 1);

        if (y.length == 0)
            setAlertHidden(true);

        if (event.shiftKey) {
            y = [];
            setAlerts(y);
            setAlertHidden(true);
            return;
        }

        setActiveStep(0);
        // if ((step + 1) <= (y.length - 1)) {
        //     setActiveStep(step + 1);
        // } else {
        //     setActiveStep(step - 1);
        // }
        setAlerts(y);
    }

    function handleSnoozeClick(event: any): void {
        // do nothing for now
        if (window.pywebview.api !== null) {
            const curr = [...alerts];
            const id = curr[activeStep].alertId;
            console.log(`Snoozing ${id}`);
            const p = window.pywebview.api.snooze_alert(id);
            p.then((r: string) => {
                checkApiResponse2(r, addMessage);
            });
            handleAlertClose(event);
        }
    }

    // This function gets called from python
    //
    // json: a JSON object of all alert msgs keyed to the alert title+id
    // keys have this format: 'ALERTNAME+ALERTDBID' ex Texas+3
    function showSpotAlert(json: any) {
        //let data = json;
        //console.log(json);
        //console.log(typeof json);
        const data = JSON.parse(json);
        const currAlerts = [...alerts];

        const k = Object.keys(data);
        // console.log(k);

        k.forEach((key) => {
            const spots = data[key];

            const alertName = key.split('+')[0];
            const alertId = key.split('+')[1];
            const alertInt = parseInt(alertId || '-1');

            spots.forEach((alertMsg: any) => {
                //console.log('alertMsg: ' + alertMsg);
                const alertData = alertMsg;//JSON.parse(alertMsg);
                const text = `📢 New ref ${alertData.location}: ${alertData.activator} @ ${alertData.reference} 🔸 ${alertData.mode}(${alertData.freq})`;
                currAlerts.push({ title: alertName, msg: text, alertId: alertInt, freq: alertData.freq, mode: alertData.mode, spotId: alertData.spotId });
            });
        });

        setAlerts(currAlerts);
    }

    React.useEffect(() => {
        // if (contextData.themeMode == 'dark')
        //     setRefreshBtnColor('primary')
        // else if (contextData.themeMode == 'light')
        //     // using primary on light makes it green on green
        //     setRefreshBtnColor('secondary')
    }, [contextData.themeMode]);

    React.useEffect(() => {
        const x = [...alerts];

        // there's no data in alerts, we need to hide it
        if (x.length == 0) {
            // console.log('hiding alerts');
            setAlertHidden(true);
            return;
        }

        setAlertHidden(false);
    }, [alerts]);

    React.useEffect(() => {
        if (window.pywebview !== undefined && window.pywebview.api !== null)
            initAlertFunc();
        else
            window.addEventListener('pywebviewready', initAlertFunc);

        function initAlertFunc() {
            if (!window.pywebview.state) {
                window.pywebview.state = {}
            }

            window.pywebview.state.showSpotAlert = showSpotAlert;
        }
    }, []);

    const [activeStep, setActiveStep] = React.useState(0);

    const handleNext = () => {
        setActiveStep((prevActiveStep) => prevActiveStep + 1);
    };

    const handleBack = () => {
        setActiveStep((prevActiveStep) => prevActiveStep - 1);
    };

    const handleSpotClick = () => {
        const spotId = alerts[activeStep]?.spotId;
        // setting spotId in ctx is connected to HandleSpotRowClick
        const newCtxData = { ...contextData };
        console.log('ALERT: setting spot to ' + spotId);
        newCtxData.spotId = spotId;
        setData(newCtxData);
    }

    return (
        <div>
            {(!alertHidden) &&
                <Box className='alert-area' sx={{
                    borderRadius: (theme) => `${theme.shape.borderRadius}px`
                }}>
                    <Box sx={{
                        bgcolor: 'alertBackground.default',
                        maxWidth: '600px',
                        width: '100%',
                        fontSize: 'smaller',
                        display: 'flex',
                        padding: '2px',
                    }}>
                        <InfoOutlinedIcon sx={{
                            marginLeft: '7px',
                            marginRight: '4px',
                            height: 'auto',
                            padding: '2px',
                            color: 'info.main'
                        }} />
                        <div className='alert-content' onClick={handleSpotClick}>
                            <Box className='alert-title'
                                sx={{
                                    color: 'primary.main'
                                }}>
                                Alert from: {alerts[activeStep]?.title}
                            </Box>
                            <FreqButton
                                activator={'none'}
                                frequency={alerts[activeStep]?.freq}
                                mode={alerts[activeStep]?.mode}
                                buttonVariant={'text'}
                                displayText={alerts[activeStep]?.msg}
                                widthSx='100%'
                                buttonSize='small'
                                color='alert'
                                sx={{
                                    padding: '4px 4px',
                                    lineHeight: '1.25rem'
                                }} />
                        </div>
                        <IconButton
                            sx={{ height: 'fit-content' }}
                            size='small'
                            color='alert'
                            onClick={handleSnoozeClick}
                            title='Snooze this alert for 10 minutes'>
                            <SnoozeIcon sx={{ fontSize: '0.80rem' }} />
                        </IconButton>
                        <IconButton
                            sx={{ height: 'fit-content' }}
                            size='small'
                            color='alert'
                            onClick={handleAlertClose}
                            title='Dismiss (Shift+click to dismiss all)'>
                            <CloseIcon sx={{ fontSize: '0.80rem' }} />
                        </IconButton>
                    </Box>
                    <MobileStepper
                        variant="dots"
                        color='secondary'
                        steps={alerts.length}
                        position="static"
                        activeStep={activeStep}
                        sx={{
                            maxWidth: 600,
                            flexGrow: 1,
                            backgroundColor: 'alertBackground.paper',
                            '& .MuiMobileStepper-dotActive': {
                                backgroundColor: (theme) => theme.palette.secondary.main,
                            }
                        }}
                        nextButton={
                            <Button size="small"
                                color='secondary'
                                onClick={handleNext}
                                disabled={activeStep === alerts.length - 1}>
                                <KeyboardArrowRight sx={{ fontSize: '0.80rem' }} />
                            </Button>
                        }
                        backButton={
                            <Button
                                color='secondary'
                                size="small"
                                onClick={handleBack}
                                disabled={activeStep === 0}>
                                <KeyboardArrowLeft sx={{ fontSize: '0.80rem' }} />
                            </Button>
                        } />
                </Box>
            }
        </div >

    );
}
