import * as React from 'react';
import LeafMap from './Map'
import { useAppContext } from '../AppContext';
import { getParkStats } from '../Utilities/pota';
import { ParkStats } from '../../@types/PotaTypes';

import './ParkInfo.scss'
import { checkApiResponse2 } from '../Utilities/util';
import ProgramIcon from '../Icons/ProgramIcon';
import { useMessageQueue } from '../MessageContext';
import { Typography } from '@mui/material';


export default function ParkInfo() {
    const { contextData } = useAppContext();
    const [stats, setStats] = React.useState<ParkStats | null>(null);
    const [hunts, setHunts] = React.useState(0);
    const [newBand, setNewBand] = React.useState(false);
    //const [bandsText, setBandsText] = React.useState("");
    const { addMessage } = useMessageQueue();

    function onParkChange() {
        const park = contextData?.park?.reference || '';
        if (park === null || park === '')
            return;

        const freq = contextData?.qso?.freq;

        if (contextData?.park?.parktypeId != 0) {
            getParkStats(park).then((x: ParkStats) => {
                setStats(x);
            });
        }

        window.pywebview.api.get_park_hunts(park).then((j: string) => {
            const o = checkApiResponse2(j, addMessage);
            const hunts = parseInt(o.count);
            setHunts(hunts);
        });

        if (freq !== null || freq !== '') {
            window.pywebview.api.get_park_hunted_bands(freq, park).then((j: string) => {
                const o = checkApiResponse2(j, addMessage);
                // const bandTxt = o.bands;
                const nb = o.new_band;
                setNewBand(nb);
                // setBandsText("Hunted on: " + bandTxt);
            });
        }
    }

    React.useEffect(() => {
        onParkChange();
    }, [contextData.park]);

    return (
        <div id="parkInfo">
            <div id="parkTitleContainer">
                {contextData && contextData?.park && contextData?.park?.parktypeId != 0 && (
                    parkTitle()
                )}
                {contextData && contextData?.park?.parktypeDesc == 'SOTA SUMMIT' && (
                    summitTitle()
                )}
                {contextData && contextData?.park?.parktypeDesc == 'WWFF LOCATION' && (
                    wwffTitle()
                )}
                {contextData && contextData?.park?.parktypeDesc == 'WWBOTA REF' && (
                    bunkerTitle()
                )}
                {contextData && contextData?.park?.parktypeDesc == 'WHOTA REF' && (
                    wahoTitle()
                )}
                <hr role='separator' className='sep' />
            </div>
            <LeafMap />
            <div id="parkStatsContainer">
                {stats && contextData?.park && contextData?.park?.parktypeId != 0 && (
                    <>
                        {parkStats()} <br />
                        {firstActivator()} <br />
                        {locationDesc()} <br />
                        {contextData?.qso?.county !== "" && (
                            <>
                                <span style={{ overflow: "hidden" }}>CNTY: {contextData?.qso?.county}</span>
                                <br />
                            </>
                        )}
                        {parkHunts()}
                    </>
                )}
                {contextData?.park?.parktypeDesc == 'SOTA SUMMIT' && (
                    <>
                        {summitInfo()}
                        {locationDesc()} <br />
                        {contextData?.qso?.county !== "" && (
                            <>
                                <span style={{ overflow: "hidden" }}>CNTY: {contextData?.qso?.county}</span>
                                <br />
                            </>
                        )}
                        {parkHunts()}
                    </>
                )}
                {contextData?.park?.parktypeDesc == 'WWFF LOCATION' && (
                    <>
                        {wwffInfo()} <br />
                        {locationDesc()} <br />
                        {contextData?.qso?.county !== "" && (
                            <>
                                <span style={{ overflow: "hidden" }}>CNTY: {contextData?.qso?.county}</span>
                                <br />
                            </>
                        )}
                        {parkHunts()}
                    </>
                )}

                {contextData && contextData?.park?.parktypeDesc == 'WWBOTA REF' && (
                    <>
                        {bunkerInfo()} <br />
                        {locationDesc()} <br />
                        {parkHunts()}
                    </>
                )}
                {contextData && contextData?.park?.parktypeDesc == 'WHOTA REF' && (
                    <>
                        {wahoInfo()} <br />
                        {locationDesc()} <br />
                        {parkHunts()}
                    </>
                )}
            </div>
        </div>
    );

    function parkTitle(): React.ReactNode {
        const url = `https://pota.app/#/park/${contextData?.park?.reference}`;
        const text = `${contextData?.park?.reference} - ${contextData?.park?.name} ${contextData?.park?.parktypeDesc}`;

        return <>
            <ProgramIcon sig="POTA" />
            <span id="parkTitle" onClick={() => {
                window.open(url);
            }}>{text}</span>
        </>;
    }

    function parkStats(): React.ReactNode {
        return <span>{stats?.activations}/{stats?.attempts} activations with {stats?.contacts} QSOs </span>;
    }

    function firstActivator(): React.ReactNode {
        return <span>First activator: {contextData?.park?.firstActivator} on {contextData?.park?.firstActivationDate} </span>;
    }
    function locationDesc(): React.ReactNode {
        return <span style={{ overflow: "hidden" }}>LOC: {contextData?.park?.locationDesc}</span>;
    }
    function parkHunts(): React.ReactNode {
        return <>
            <Typography
                component={'span'}
                sx={{
                    fontSize: 'larger',
                    color: (hunts == 0) ? 'error.main' : 'success.main'
                }}>
                You have {hunts} QSOs for {contextData?.park?.reference}
            </Typography>
            <br />
            {hunts == 0 && (
                <Typography component={'span'}
                    className='label'
                    sx={{
                        backgroundColor: (theme) => theme.palette.newRefBadge.main,
                        color: (theme) => theme.palette.newRefBadge.contrastText
                    }}>
                    NEW REF
                </Typography>
                // <span className="label label-danger">NEW REF</span>
            )}
            {newBand && (
                <Typography component={'span'}
                    className='label'
                    sx={{
                        backgroundColor: (theme) => theme.palette.newBandBadge.main,
                        color: (theme) => theme.palette.newBandBadge.contrastText
                    }}>
                    NEW BAND
                </Typography>
                // <span className="label label-warning" title={bandsText}>NEW BAND</span>
            )}
        </>;
    }

    function summitTitle(): React.ReactNode {
        const url = `${contextData?.park?.website}`;
        const text = `${contextData?.park?.reference} - ${contextData?.park?.name}`;

        return <>
            <ProgramIcon sig='SOTA' />
            <span id="parkTitle" onClick={() => {
                window.open(url);
            }}>{text}</span>
        </>;
    }

    function summitInfo(): React.ReactNode {
        // for random summit info we hijack some of the not-displayed pieces of park info
        return <>
            <span>region: {contextData?.park?.locationName}</span> <br />
            <span>entity: {contextData?.park?.entityName}</span> <br />
            <span>points: {contextData?.park?.accessMethods}</span> <br />
            <span>alt: {contextData?.park?.activationMethods}</span> <br />
        </>;
    }

    function wwffTitle(): React.ReactNode {
        const url = `${contextData?.park?.website}`;
        const text = `${contextData?.park?.reference} - ${contextData?.park?.name}`;

        return <>
            <ProgramIcon sig='WWFF' />
            <span id="parkTitle" onClick={() => {
                console.log(url);
                window.open(url);
            }}>{text}</span>
        </>;
    }

    function wwffInfo(): React.ReactNode {
        // for random summit info we hijack some of the not-displayed pieces of park info
        return <>
            <span>dxcc: {contextData?.park?.locationDesc}</span> <br />
        </>;
    }

    function bunkerTitle(): React.ReactNode {
        const text = `${contextData?.park?.reference} - ${contextData?.park?.name}`;
        return <>
            <ProgramIcon sig="WWBOTA" />
            <span id="parkTitle">{text}</span>
        </>;
    }

    function bunkerInfo(): React.ReactNode {
        return <>
            <span>scheme: {contextData?.park?.locationDesc}</span> <br />
            <span>type: {contextData?.park?.locationName}</span> <br />
        </>;
    }

    function wahoTitle(): React.ReactNode {
        const text = `${contextData?.park?.reference} - ${contextData?.park?.name}`;
        const url = `${contextData?.park?.website}`;
        return <>
            <ProgramIcon sig="WHOTA" />
            <span id="parkTitle" onClick={() => {
                window.open(url);
            }}>{text}</span>
        </>;
    }

    function wahoInfo(): React.ReactNode {
        return <>
            <span>name: {contextData?.park?.name}</span> <br />
        </>;
    }

}